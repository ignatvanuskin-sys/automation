import re
import html
import logging
import uuid
from datetime import datetime, timedelta
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import messages
import keyboards
import config
import storage
import scheduler
from tz_utils import get_now
from emoji_config import E, P, I
from handlers.start import ContactStates
from utils import edit_with_retry, notify_admins

logger = logging.getLogger(__name__)

router = Router()

_REQUIRED = {
    "cb_choose_date": (),
    "cb_choose_time": ("date",),
    "cb_add_to_waitlist": ("date",),
    "handle_enter_name": ("date", "time", "service", "price"),
    "cb_use_tg_name": ("date", "time", "service", "price"),
}

async def _fsm_guard(callback_or_msg, state: FSMContext, *required_keys: str) -> dict | None:
    data = await state.get_data()
    missing = [k for k in required_keys if k not in data or data[k] is None]
    if not missing:
        return data
    logger.warning("FSM guard: missing keys %s, data=%s", missing, list(data.keys()))
    await state.clear()
    text = f"{E.RELOAD} Сессия устарела. Начни бронирование заново — /start"
    from aiogram.types import CallbackQuery as _CQ, Message as _Msg
    if isinstance(callback_or_msg, _CQ):
        await callback_or_msg.answer(text, show_alert=True)
        try:
            await callback_or_msg.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        await callback_or_msg.message.answer(text, reply_markup=keyboards.main_menu_kb(), parse_mode="HTML")
    else:
        await callback_or_msg.answer(text, reply_markup=keyboards.main_menu_kb(), parse_mode="HTML")
    return None

async def _finalize_booking(booking: dict, booking_id: str, send_fn, bot, discount_info: str = "") -> None:
    date_str = keyboards._format_date(booking["date"])
    price_fmt = "{:,}".format(booking["price"]).replace(",", " ")
    duration = storage.normalize_duration_minutes(
        booking.get("duration_minutes") or config.get_activity_duration(booking.get("service", ""))
    )
    players = booking.get("participants", 1)
    # duration text
    if duration % 60 == 0:
        dur_text = f"{duration//60} ч"
    elif duration > 60:
        dur_text = f"{duration//60} ч {duration%60} мин"
    else:
        dur_text = f"{duration} мин"
    text = messages.BOOKING_CONFIRMED.format(
        date=date_str,
        time=booking["time"],
        activity=html.escape(booking["service"]),
        price=price_fmt,
        address=html.escape(config.VENUE_ADDRESS),
        players=players,
        duration=dur_text,
    )
    if discount_info:
        text += "\n\n" + html.escape(discount_info)
    await send_fn(text, keyboards.booking_success_kb(booking_id), "HTML")

    admin_text = messages.ADMIN_BOOKING_NOTIFY.format(
        name=html.escape(booking["name"]),
        service=html.escape(booking["service"]),
        date=date_str,
        time=booking["time"],
        price=booking["price"],
        players=players,
    )
    admin_text += f"\n{E.CLOCK} Длительность: {dur_text}"
    admin_text += f"\n{E.PEOPLE} Игроков: {players}"
    await notify_admins(bot, admin_text)

    bwi = booking.copy()
    bwi["id"] = booking_id
    await scheduler.schedule_reminders(bot, bwi)
    # Portal VR: update slots json for n8n after each booking
    try:
        await storage.write_slots_json(booking["date"])
    except Exception as e:
        logger.warning(f"write_slots_json after booking failed: {e}")

async def _safe_edit(msg, text, reply_markup=None, parse_mode="HTML"):
    try:
        await msg.edit_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as _e:
        if "message is not modified" not in str(_e).lower():
            try:
                await msg.answer(text, reply_markup=reply_markup, parse_mode=parse_mode)
            except Exception:
                pass

async def _apply_discounts(telegram_id: int, base_price: int) -> tuple[int, str, int]:
    final_price = base_price
    info_parts = []
    try:
        loyalty = await storage.get_loyalty(telegram_id)
        if loyalty:
            visits = loyalty.get("visits", 0) or 0
            if visits > 0 and visits % config.LOYALTY_VISIT_INTERVAL == 0:
                discount_amount = int(base_price * config.LOYALTY_DISCOUNT_PERCENT / 100)
                final_price -= discount_amount
                info_parts.append(
                    f"{E.GIFT} Скидка лояльности {config.LOYALTY_DISCOUNT_PERCENT}% — −{discount_amount:,} ₸".replace(",", " ")
                )
            bonuses = loyalty.get("bonuses", 0) or 0
            if bonuses > 0:
                max_bonus_spend = max(0, final_price // 2)
                bonus_spend = min(bonuses, max_bonus_spend)
                if bonus_spend > 0:
                    final_price -= bonus_spend
                    info_parts.append(
                        f"{E.GIFT} Бонусы списаны — −{bonus_spend:,} ₸ (осталось: {bonuses - bonus_spend})".replace(",", " ")
                    )
                    return max(0, final_price), "".join(info_parts), bonus_spend
    except Exception as e:
        logger.warning(f"_apply_discounts failed for {telegram_id}: {e}")
    return max(0, final_price), "".join(info_parts), 0

def _format_duration(duration_minutes: int | None) -> str:
    duration = storage.normalize_duration_minutes(duration_minutes)
    if duration % 60 == 0:
        hours = duration // 60
        return f"{hours} ч"
    if duration > 60:
        return f"{duration // 60} ч {duration % 60} мин"
    return f"{duration} мин"

def _slot_range_fits_time_slots(start_time: str, duration_minutes: int | None, time_slots: list[str]) -> bool:
    required_slots = storage.slot_times_for_range(start_time, duration_minutes)
    available = set(time_slots)
    return all(slot in available for slot in required_slots)

class BookingStates(StatesGroup):
    choose_service = State()  # we keep name for compat but it's activity
    choose_players = State()
    choose_date = State()
    choose_time = State()
    enter_name = State()
    confirm = State()
    enter_review_comment = State()

async def _get_next_dates(count: int = 7) -> list[str]:
    """Portal VR: ближайшие 7 дней (все дни недели, клуб открыт ежедневно)."""
    today = get_now(config.TIMEZONE).date()
    dates = []
    for i in range(count):
        d = today + timedelta(days=i)
        dates.append(d.strftime("%Y-%m-%d"))
    return dates

def _generate_time_slots(date_str: str) -> list[str]:
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return config.TIME_SLOTS
    weekday = d.weekday()
    day_names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    day_name = day_names[weekday]
    hours = config.WORKING_HOURS.get(day_name, (10, 22))
    start_h, end_h = hours
    slots = []
    for h in range(start_h, end_h):
        slots.append(f"{h:02d}:00")
        slots.append(f"{h:02d}:30")
    return slots

async def _get_available_slots(date_str: str, master: str = None, duration_minutes: int | None = None) -> dict[str, str]:
    master = master or config.MASTER_NAME
    duration = storage.normalize_duration_minutes(duration_minutes)
    slots = {}
    booked_slots = []
    locked = set()
    unavailable_periods = []
    if date_str:
        try:
            booked_slots = await storage.get_booked_slots(date_str, master)
        except Exception as e:
            logger.error(f"Failed to get booked slots: {e}")
        try:
            locked = await storage.get_locked_slots(date_str, master)
        except Exception as e:
            logger.warning(f"Failed to check slot_locks: {e}")
        try:
            unavailable_periods = await storage.get_unavailable_periods_for_date(date_str, master)
        except Exception as e:
            logger.warning(f"Failed to check unavailable periods: {e}")
    time_slots = _generate_time_slots(date_str)
    now = get_now(config.TIMEZONE)
    today_str = now.strftime("%Y-%m-%d")
    locked_set = set(locked)
    booked_map = {}
    for b in booked_slots:
        start = b["time"]
        dur = b.get("duration_minutes")
        slices = storage.slot_times_for_range(start, dur)
        for s in slices:
            booked_map[s] = True
    unavailable_map = set()
    for p in unavailable_periods:
        dur = storage._duration_between(p["start_time"], p["end_time"])
        slices = storage.slot_times_for_range(p["start_time"], dur)
        for s in slices:
            unavailable_map.add(s)
    for t in time_slots:
        requested_slices = storage.slot_times_for_range(t, duration)
        if not _slot_range_fits_time_slots(t, duration, time_slots):
            continue
        if any(s in locked_set or s in booked_map or s in unavailable_map for s in requested_slices):
            slots[t] = "busy"
            continue
        elif date_str == today_str:
            try:
                h, m = int(t[:2]), int(t[3:])
                slot_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
                cutoff = now + timedelta(minutes=config.MIN_BOOKING_ADVANCE_MINUTES)
                if slot_dt > cutoff:
                    slots[t] = "free"
            except Exception:
                slots[t] = "free"
        else:
            slots[t] = "free"
    return slots

# ========= Entry: Забронировать =========
@router.callback_query(F.data == "book")
async def cb_book(callback: CallbackQuery, state: FSMContext):
    telegram_id = callback.from_user.id
    if await storage.is_user_blocked(telegram_id):
        text = f"{E.LOCK_CLOSED} <b>Бронирование недоступно</b>\n\nСвяжись с администратором."
        try:
            await callback.message.edit_text(text, reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        except Exception:
            await callback.message.answer(text, reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        await callback.answer()
        return
    user = await storage.get_user(telegram_id)
    if not user or not user.get("phone"):
        text = "<b>Для бронирования укажи номер телефона</b> {E.PROFILE}\n\n"
        text += "Введи номер (например: +7 700 123 45 67)\n"
        text += f"или нажми «{E.PROFILE} Поделиться номером»"
        try:
            await callback.message.edit_text(
                text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Поделиться номером", callback_data="share_phone")],
                    [InlineKeyboardButton(text="Назад", callback_data="main_menu")]
                ]),
                parse_mode="HTML"
            )
        except Exception:
            await callback.message.answer(
                text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Поделиться номером", callback_data="share_phone")],
                    [InlineKeyboardButton(text="Назад", callback_data="main_menu")]
                ]),
                parse_mode="HTML"
            )
        await state.set_state(ContactStates.waiting_contact)
        await callback.answer()
        return
    if await storage.has_active_booking(telegram_id):
        try:
            await callback.message.edit_text(messages.max_bookings_reached_text(), reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        except Exception:
            await callback.message.answer(messages.max_bookings_reached_text(), reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        await callback.answer()
        return
    if not await storage.user_rate_limit_check(telegram_id, window=config.RATE_LIMIT_WINDOW, max_attempts=config.MAX_BOOKING_ATTEMPTS):
        try:
            await callback.message.edit_text(messages.RATE_LIMIT, reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        except Exception:
            await callback.message.answer(messages.RATE_LIMIT, reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        await callback.answer()
        return
    await state.update_data(master=config.MASTER_NAME)
    await state.set_state(BookingStates.choose_service)
    await _safe_edit(callback.message, messages.CHOOSE_ACTIVITY, reply_markup=await keyboards.services_kb(), parse_mode="HTML")
    await callback.answer()

# ========= Choose Activity =========
@router.callback_query(F.data.startswith("service:"), BookingStates.choose_service)
async def cb_choose_service(callback: CallbackQuery, state: FSMContext):
    service_key = callback.data.split(":", 1)[1]
    service_name = None
    price = None
    if service_key.isdigit():
        idx = int(service_key)
        service_items = list(config.ACTIVITIES.items())
        if 0 <= idx < len(service_items):
            service_name, info = service_items[idx]
            price = info["price"]
    else:
        service_name = service_key
        info = config.ACTIVITIES.get(service_name)
        price = info["price"] if info else None
    if not service_name or service_name not in config.ACTIVITIES:
        await callback.answer(f"{E.CROSS} Активность не найдена", show_alert=True)
        return
    info = config.ACTIVITIES[service_name]
    price = info["price"]
    duration = info["duration"]
    await state.update_data(service=service_name, price=price, duration_minutes=duration, activity_type=info.get("type", "single"), min_players=info.get("min_players", 1), max_players=info.get("max_players", 2))
    # If group activity -> ask players count
    if info.get("type") == "group":
        await state.set_state(BookingStates.choose_players)
        # show players keyboard
        text = f"{E.BOT} <b>Выбрано:</b> {html.escape(service_name)} {E.VR}\n{E.COIN} {price} ₸\n{E.CLOCK} {duration} мин\n\n" + messages.CHOOSE_PLAYERS
        await _safe_edit(callback.message, text, reply_markup=keyboards.players_kb(service_name), parse_mode="HTML")
    else:
        # single: default 1-2, but still allow 1 as default, skip players step
        await state.update_data(participants=1)
        await state.set_state(BookingStates.choose_date)
        dates = await _get_next_dates()
        text = f"{E.CHECK} <b>Выбрано:</b> {html.escape(service_name)} — {price} ₸\n{E.CLOCK} {duration} мин\n{E.PEOPLE} 1 игрок\n\n" + messages.CHOOSE_DATE
        await _safe_edit(callback.message, text, reply_markup=keyboards.dates_kb(dates), parse_mode="HTML")
    await callback.answer()

# ========= Choose Players (group only) =========
@router.callback_query(F.data.startswith("players:"), BookingStates.choose_players)
async def cb_choose_players(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    try:
        n = int(callback.data.split(":", 1)[1])
    except Exception:
        await callback.answer("Неверное количество", show_alert=True)
        return
    service_name = data.get("service", "")
    ok, msg = config.validate_players(service_name, n)
    if not ok:
        await callback.answer(msg, show_alert=True)
        return
    await state.update_data(participants=n)
    await state.set_state(BookingStates.choose_date)
    dates = await _get_next_dates()
    info = config.ACTIVITIES.get(service_name, {})
    price = info.get("price", data.get("price", 0))
    duration = info.get("duration", data.get("duration_minutes", 60))
    text = f"{E.CHECK} <b>{html.escape(service_name)}</b> — {price} ₸\n{E.PEOPLE} Игроков: {n}\n{E.CLOCK} {duration} мин\n\n" + messages.CHOOSE_DATE
    await _safe_edit(callback.message, text, reply_markup=keyboards.dates_kb(dates), parse_mode="HTML")
    await callback.answer()

@router.message(BookingStates.choose_players)
async def handle_enter_players(message: Message, state: FSMContext):
    data = await state.get_data()
    service_name = data.get("service", "")
    txt = (message.text or "").strip()
    if not txt.isdigit():
        await message.answer(f"{E.CROSS} Введи число от {data.get('min_players',1)} до {data.get('max_players',10)} или выбери кнопку.", parse_mode="HTML")
        return
    n = int(txt)
    ok, msg = config.validate_players(service_name, n)
    if not ok:
        await message.answer(f"{E.CROSS} {msg}", parse_mode="HTML")
        return
    await state.update_data(participants=n)
    await state.set_state(BookingStates.choose_date)
    dates = await _get_next_dates()
    info = config.ACTIVITIES.get(service_name, {})
    price = info.get("price", data.get("price", 0))
    duration = info.get("duration", data.get("duration_minutes", 60))
    text = f"{E.CHECK} <b>{html.escape(service_name)}</b> — {price} ₸\n{E.PEOPLE} Игроков: {n}\n{E.CLOCK} {duration} мин\n\n" + messages.CHOOSE_DATE
    await message.answer(text, reply_markup=keyboards.dates_kb(dates), parse_mode="HTML")

# ========= Choose Date =========
@router.callback_query(F.data.startswith("date:"))
async def cb_choose_date(callback: CallbackQuery, state: FSMContext):
    _state = await state.get_state()
    if _state != BookingStates.choose_date.state:
        await callback.answer("Сессия устарела. Нажми «{E.BOT} Забронировать» снова.", show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        return
    date_str = callback.data.split(":", 1)[1]
    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        await callback.answer(f"{E.CROSS} Неверная дата", show_alert=True)
        return
    today = get_now(config.TIMEZONE).date()
    if selected_date < today:
        await callback.answer(f"{E.CROSS} Нельзя выбрать прошедшую дату", show_alert=True)
        return
    if selected_date > today + timedelta(days=60):
        await callback.answer(f"{E.CROSS} Нельзя бронировать более чем на 60 дней вперёд", show_alert=True)
        return
    await state.update_data(date=date_str)
    await state.set_state(BookingStates.choose_time)
    try:
        data = await state.get_data()
        slots = await _get_available_slots(date_str, duration_minutes=data.get("duration_minutes"))
    except Exception as e:
        logger.error(f"Failed to get available slots: {e}")
        slots = {t: "free" for t in _generate_time_slots(date_str)}
    free_count = sum(1 for status in slots.values() if status == "free")
    busy_count = sum(1 for status in slots.values() if status == "busy")
    if not any(v == "free" for v in slots.values()):
        await callback.answer("На этот день свободных слотов нет. Выбери другой день. {E.BOT}", show_alert=True)
        return
    date_formatted = keyboards._format_date(date_str)
    text = messages.date_selected(date_formatted)
    text = text.replace("Выбери свободный слот:", f"Свободно: {free_count} | Занято: {busy_count}\n\nВыбери свободный слот:")
    await _safe_edit(callback.message, text, reply_markup=keyboards.time_slots_kb(slots), parse_mode="HTML")
    await callback.answer()

# ========= Choose Time =========
@router.callback_query(F.data.startswith("time:"), BookingStates.choose_time)
async def cb_choose_time(callback: CallbackQuery, state: FSMContext):
    time_str = callback.data.split(":", 1)[1]
    data = await state.get_data()
    date_str = data.get("date", "")
    try:
        available_slots = await _get_available_slots(date_str, duration_minutes=data.get("duration_minutes"))
        slot_status = available_slots.get(time_str)
        if slot_status is None:
            await callback.answer(f"Слот недоступен. Минимум {config.MIN_BOOKING_ADVANCE_MINUTES} мин до сеанса.", show_alert=True)
            return
        elif slot_status != "free":
            await callback.answer(f"{E.CROSS} Этот слот уже занят! Выбери другое время. {E.BOT}", show_alert=True)
            slots = await _get_available_slots(date_str, duration_minutes=data.get("duration_minutes"))
            free_count = sum(1 for status in slots.values() if status == "free")
            busy_count = sum(1 for status in slots.values() if status == "busy")
            date_formatted = keyboards._format_date(date_str)
            text = messages.date_selected(date_formatted)
            text = text.replace("Выбери свободный слот:", f"Свободно: {free_count} | Занято: {busy_count}\n\nВыбери свободный слот:")
            try:
                await callback.message.edit_text(text, reply_markup=keyboards.time_slots_kb(slots), parse_mode="HTML")
            except Exception:
                pass
            return
    except Exception as e:
        logger.error(f"Failed to verify slot availability: {e}")
    available_slots = _generate_time_slots(data.get("date", ""))
    if time_str not in available_slots:
        await callback.answer(f"{E.CROSS} Неверное время", show_alert=True)
        return
    lock_owner_token = uuid.uuid4().hex
    lock_acquired = await storage.create_slot_lock(
        date_str, time_str, config.MASTER_NAME, duration_minutes=data.get("duration_minutes"), owner_id=callback.from_user.id, owner_token=lock_owner_token,
    )
    if not lock_acquired:
        await callback.answer(f"{E.CROSS} Слот только что заняли. Выбери другое время.", show_alert=True)
        slots = await _get_available_slots(date_str, duration_minutes=data.get("duration_minutes"))
        free_count = sum(1 for status in slots.values() if status == "free")
        busy_count = sum(1 for status in slots.values() if status == "busy")
        date_formatted = keyboards._format_date(date_str)
        text = messages.date_selected(date_formatted)
        text = text.replace("Выбери свободный слот:", f"Свободно: {free_count} | Занято: {busy_count}\n\nВыбери свободный слот:")
        await _safe_edit(callback.message, text, reply_markup=keyboards.time_slots_kb(slots), parse_mode="HTML")
        return
    await state.update_data(time=time_str, lock_owner_token=lock_owner_token)
    await state.set_state(BookingStates.enter_name)
    data_so_far = await state.get_data()
    text = f"{E.FILE} <b>Шаг 5 — Твоё имя</b> {E.PROFILE}\n\n"
    text += f"Бронируешь:\n"
    text += f"{E.BOT} {html.escape(data_so_far.get('service',''))}\n"
    text += f"{E.PEOPLE} Игроков: {data_so_far.get('participants',1)}\n"
    text += f"{E.CALENDAR} {keyboards._format_date(data_so_far.get('date',''))} в {time_str}\n\n"
    text += f"{E.CLOCK} Длительность: {_format_duration(data_so_far.get('duration_minutes'))}\n\n"
    text += f"{E.PROFILE} <b>Как к тебе обращаться?</b>\n"
    text += "Введи имя текстом. Только буквы, без цифр."
    tg_name = callback.from_user.first_name or ""
    await state.update_data(tg_name_suggestion=tg_name)
    name_rows = []
    if tg_name and re.match(r'^[a-zA-Zа-яА-ЯёЁ\s\-\']+$', tg_name) and re.search(r'[a-zA-Zа-яА-ЯёЁ]', tg_name) and len(tg_name) <= 50:
        name_rows.append([InlineKeyboardButton(text=f"Использовать «{tg_name}»", callback_data="use_tg_name")])
    name_rows.append([InlineKeyboardButton(text="К выбору времени", callback_data="back_to_time", icon_custom_emoji_id=I.BACK)])
    name_rows.append([InlineKeyboardButton(text="Отмена", callback_data="cancel_booking", icon_custom_emoji_id=I.CROSS)])
    back_kb = InlineKeyboardMarkup(inline_keyboard=name_rows)
    await _safe_edit(callback.message, text, reply_markup=back_kb, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "use_tg_name", BookingStates.enter_name)
async def cb_use_tg_name(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    name = data.get("tg_name_suggestion", "")
    if not name:
        await callback.answer(f"{E.CROSS} Имя не найдено, введи вручную", show_alert=True)
        return
    await state.update_data(name=name)
    # Go to confirmation screen instead of immediate save
    await _show_confirm_screen(callback.message, state, callback.from_user, edit=True)
    await callback.answer()

@router.callback_query(F.data.startswith("waitlist:"), BookingStates.choose_time)
async def cb_waitlist(callback: CallbackQuery, state: FSMContext):
    time_str = callback.data.split(":", 1)[1]
    telegram_id = callback.from_user.id
    data = await _fsm_guard(callback, state, "date", "service")
    if data is None:
        return
    duration = data.get("duration_minutes") or config.get_activity_duration(data["service"])
    try:
        available_slots = await _get_available_slots(data["date"], duration_minutes=duration)
        if available_slots.get(time_str) != "busy":
            await callback.answer("Этот слот больше недоступен для листа ожидания.", show_alert=True)
            return
    except Exception as e:
        logger.error(f"Failed to revalidate waitlist slot: {e}")
        await callback.answer("Не удалось проверить слот. Попробуй снова.", show_alert=True)
        return
    existing_waitlist = await storage.get_waitlist_for_slot(data["date"], time_str, config.MASTER_NAME)
    if any(wl["telegram_id"] == telegram_id and wl["status"] == "waiting" for wl in existing_waitlist):
        try:
            await callback.message.edit_text(f"{E.INFO} Ты уже в листе ожидания на это время.\n\nМы уведомим, если слот освободится. {E.BOT}", reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        except Exception:
            await callback.message.answer(f"{E.INFO} Ты уже в листе ожидания на это время.\n\nМы уведомим, если слот освободится. {E.BOT}", reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        await callback.answer()
        return
    _wl_count = await storage.get_user_waitlist_count(telegram_id)
    if _wl_count >= 5:
        await callback.answer("Максимум 5 записей в листе ожидания.", show_alert=True)
        return
    added = await storage.add_to_waitlist(telegram_id=telegram_id, name=callback.from_user.first_name or "", master=config.MASTER_NAME, service=data["service"], date=data["date"], time=time_str, duration_minutes=duration)
    if not added:
        await callback.answer("Не удалось добавить в лист ожидания.", show_alert=True)
        return
    await _safe_edit(callback.message, messages.WAITLIST_ADDED.format(date=keyboards._format_date(data["date"]), time=time_str), reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
    await callback.answer()

@router.message(BookingStates.enter_name)
async def handle_enter_name(message: Message, state: FSMContext):
    if not message.text or not message.text.strip():
        await message.answer(f"{E.CROSS} Пожалуйста, введи имя текстом.", parse_mode="HTML")
        return
    name = message.text.strip()
    if not name or len(name) > 50:
        await message.answer(f"{E.CROSS} Имя должно быть 1–50 символов.", parse_mode="HTML")
        return
    if not re.match(r'^[a-zA-Zа-яА-ЯёЁ\s\-\']+$', name):
        await message.answer(f"{E.CROSS} Имя может содержать только буквы, пробелы, дефисы и апострофы.", parse_mode="HTML")
        return
    if not re.search(r'[a-zA-Zа-яА-ЯёЁ]', name):
        await message.answer(f"{E.CROSS} Имя должно содержать хотя бы одну букву.", parse_mode="HTML")
        return
    await state.update_data(name=name)
    await _show_confirm_screen(message, state, message.from_user, edit=False)

async def _show_confirm_screen(target_msg, state: FSMContext, user, edit: bool = False):
    data = await _fsm_guard(target_msg, state, "date", "time", "service", "price")
    if data is None:
        return
    service = data["service"]
    date_str = keyboards._format_date(data["date"])
    time_str = data["time"]
    price = data["price"]
    duration = _format_duration(data.get("duration_minutes"))
    players = data.get("participants", 1)
    name = data.get("name", "")
    text = messages.BOOKING_CONFIRM.format(name=html.escape(name), activity=html.escape(service), players=players, date=date_str, time=time_str, duration=duration, price=f"{price:,}".replace(",", " "))
    kb = keyboards.confirm_booking_kb()
    if edit:
        try:
            await target_msg.edit_text(text, reply_markup=kb, parse_mode="HTML")
        except Exception:
            await target_msg.answer(text, reply_markup=kb, parse_mode="HTML")
    else:
        await target_msg.answer(text, reply_markup=kb, parse_mode="HTML")
    await state.set_state(BookingStates.confirm)

@router.callback_query(F.data == "confirm_booking", BookingStates.confirm)
async def cb_confirm_booking(callback: CallbackQuery, state: FSMContext):
    data = await _fsm_guard(callback, state, "date", "time", "service", "price", "name")
    if data is None:
        return
    telegram_id = callback.from_user.id
    booking = {
        "date": data["date"],
        "time": data["time"],
        "name": data["name"],
        "telegram_id": telegram_id,
        "username": callback.from_user.username or "",
        "master": config.MASTER_NAME,
        "service": data["service"],
        "price": data["price"],
        "duration_minutes": data.get("duration_minutes") or config.get_activity_duration(data["service"]),
        "participants": data.get("participants", 1),
        "apply_discounts": True,
    }
    try:
        booking_id = await storage.save_booking(booking)
    except Exception as e:
        logger.error(f"Failed to save booking: {e}")
        await callback.message.answer(messages.ERROR, reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        await state.clear()
        await callback.answer()
        return
    if not booking_id:
        _d2 = await state.get_data()
        await storage.release_slot_lock(_d2.get("date", ""), _d2.get("time", ""), config.MASTER_NAME, duration_minutes=_d2.get("duration_minutes"), owner_id=telegram_id, owner_token=_d2.get("lock_owner_token"))
        await callback.message.answer(messages.SLOT_BUSY, reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
        await state.set_state(BookingStates.choose_time)
        await callback.answer()
        return
    bot = callback.bot
    await _finalize_booking(booking, booking_id, lambda text, kb, pm: callback.message.answer(text, reply_markup=kb, parse_mode=pm), bot, discount_info=booking.get("discount_info", ""))
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "cancel_booking")
async def cb_cancel_booking(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if data.get("date") and data.get("time") and data.get("master"):
        await storage.release_slot_lock(data["date"], data["time"], config.MASTER_NAME, duration_minutes=data.get("duration_minutes"), owner_id=callback.from_user.id, owner_token=data.get("lock_owner_token"))
    await state.clear()
    book_again_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{E.BOT} Забронировать снова", callback_data="book")],
        [InlineKeyboardButton(text=f"{E.HOME} Главное меню", callback_data="main_menu")],
    ])
    await callback.message.edit_text(messages.BOOKING_CANCELLED, reply_markup=book_again_kb, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "back_to_service")
async def cb_back_to_service(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if data.get("date") and data.get("time") and data.get("master"):
        await storage.release_slot_lock(data["date"], data["time"], config.MASTER_NAME, duration_minutes=data.get("duration_minutes"), owner_id=callback.from_user.id, owner_token=data.get("lock_owner_token"))
    await state.update_data(service=None, date=None, time=None, name=None, lock_owner_token=None, participants=None)
    await state.set_state(BookingStates.choose_service)
    await _safe_edit(callback.message, messages.CHOOSE_ACTIVITY, reply_markup=await keyboards.services_kb(), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "back_to_date")
async def cb_back_to_date(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if data.get("date") and data.get("time") and data.get("master"):
        await storage.release_slot_lock(data["date"], data["time"], config.MASTER_NAME, duration_minutes=data.get("duration_minutes"), owner_id=callback.from_user.id, owner_token=data.get("lock_owner_token"))
    await state.update_data(time=None, name=None, lock_owner_token=None)
    await state.set_state(BookingStates.choose_date)
    dates = await _get_next_dates()
    text = messages.CHOOSE_DATE
    if data.get("service"):
        text = f"{E.BOT} {data['service']} — {data.get('price', 0):,} ₸\n\n".replace(",", " ") + text
    await _safe_edit(callback.message, text, reply_markup=keyboards.dates_kb(dates), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "back_to_time")
async def cb_back_to_time(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if data.get("date") and data.get("time") and data.get("master"):
        await storage.release_slot_lock(data["date"], data["time"], config.MASTER_NAME, duration_minutes=data.get("duration_minutes"), owner_id=callback.from_user.id, owner_token=data.get("lock_owner_token"))
    await state.update_data(name=None, lock_owner_token=None)
    await state.set_state(BookingStates.choose_time)
    data = await state.get_data()
    slots = await _get_available_slots(data.get("date", ""), duration_minutes=data.get("duration_minutes"))
    free_count = sum(1 for status in slots.values() if status == "free")
    busy_count = sum(1 for status in slots.values() if status == "busy")
    date_formatted = keyboards._format_date(data.get('date', ''))
    text = messages.date_selected(date_formatted)
    text = text.replace("Выбери свободный слот:", f"Свободно: {free_count} | Занято: {busy_count}\n\nВыбери свободный слот:")
    await _safe_edit(callback.message, text, reply_markup=keyboards.time_slots_kb(slots), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "no_slots")
async def cb_no_slots(callback: CallbackQuery):
    await callback.answer(f"{E.INFO} Все слоты на эту дату заняты. Попробуй другую дату или встань в лист ожидания. {E.BOT}", show_alert=True)

@router.callback_query(F.data == "go_to_waitlist")
async def cb_go_to_waitlist(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    date_str = data.get("date", "")
    slots = await _get_available_slots(date_str, duration_minutes=data.get("duration_minutes"))
    busy_slots = {k: v for k, v in slots.items() if v == "busy"}
    if not busy_slots:
        await callback.answer("Нет занятых слотов для листа ожидания", show_alert=True)
        return
    text = f"{E.RELOAD} <b>Лист ожидания Portal VR</b> {E.CLOCK}\n\n"
    text += f"Выбери занятое время, на которое хочешь встать в очередь:\n\n"
    text += f"{E.INFO} Мы уведомим, если время освободится. {E.BOT}"
    buttons = []
    busy_times = list(busy_slots.keys())
    for i in range(0, len(busy_times), 4):
        row = []
        for time_str in busy_times[i:i+4]:
            row.append(InlineKeyboardButton(text=time_str, callback_data=f"waitlist:{time_str}", icon_custom_emoji_id=I.CROSS))
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="back_to_time", icon_custom_emoji_id=I.BACK)])
    await _safe_edit(callback.message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data.startswith("remind_confirm:"))
async def cb_remind_confirm(callback: CallbackQuery, bot: Bot):
    booking_id = callback.data.split(":", 1)[1]
    try:
        booking = await storage.get_booking_with_user(booking_id)
        if booking:
            notify_text = f"{E.CHECK} <b>Игрок подтвердил визит {E.BOT}</b>\n\n{E.PROFILE} {html.escape(booking['name'])} — {keyboards._format_date(booking['date'])} в {booking['time']}\n{E.BOT} {html.escape(booking['service'])} {E.PEOPLE} {booking.get('participants',1)}"
            await notify_admins(bot, notify_text)
    except Exception as e:
        logger.error(f"Failed to notify admin on remind_confirm: {e}")
    try:
        await callback.message.edit_text(f"{E.CHECK} <b>Отлично!</b> Ждём тебя в Portal VR {E.EYE}", reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
    except Exception:
        pass
    await callback.answer()

@router.callback_query(F.data.startswith("remind_cancel:"))
async def cb_remind_cancel(callback: CallbackQuery, bot: Bot):
    booking_id = callback.data.split(":", 1)[1]
    booking = await storage.cancel_booking(booking_id, telegram_id=callback.from_user.id)
    if booking:
        await scheduler.cancel_reminders(booking_id)
        try:
            await callback.message.edit_text(messages.BOOKING_CANCELLED, parse_mode="HTML")
        except Exception:
            await callback.message.answer(messages.BOOKING_CANCELLED, parse_mode="HTML")
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(config.TIMEZONE)
            visit_dt = datetime.strptime(f"{booking['date']} {booking['time']}", "%Y-%m-%d %H:%M").replace(tzinfo=tz)
            now = datetime.now(tz)
            if visit_dt - now <= timedelta(hours=2):
                admin_text = messages.CANCEL_LAST_MINUTE_ADMIN.format(name=html.escape(booking.get("name", "Неизвестно")), date=html.escape(keyboards._format_date(booking["date"])), time=html.escape(booking["time"]), service=html.escape(booking["service"]))
                await notify_admins(bot, admin_text)
        except Exception as e:
            logger.error(f"Last-minute cancel admin notify error: {e}")
        waitlist = await storage.get_waitlist_for_open_period(booking["date"], config.MASTER_NAME, booking["time"], booking.get("duration_minutes"))
        for wl in waitlist:
            try:
                text = messages.WAITLIST_OFFER.format(date=keyboards._format_date(booking["date"]), time=booking["time"])
                await bot.send_message(wl["telegram_id"], text)
                await storage.update_waitlist_status(wl["id"], "offered")
            except Exception as e:
                logger.error(f"Failed to notify waitlist {wl['telegram_id']}: {e}")
        try:
            await storage.write_slots_json(booking["date"])
        except Exception:
            pass
    else:
        try:
            await callback.message.edit_text("Бронь не найдена или уже отменена.", parse_mode="HTML")
        except Exception:
            await callback.message.answer("Бронь не найдена или уже отменена.", parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data.startswith("review:"))
async def cb_review(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split(":", 2)
    if len(parts) != 3:
        await callback.answer("Ошибка", show_alert=True)
        return
    booking_id = parts[1]
    try:
        rating = int(parts[2])
    except ValueError:
        await callback.answer("Ошибка", show_alert=True)
        return
    if rating < 1 or rating > 5:
        await callback.answer("Оценка должна быть от 1 до 5", show_alert=True)
        return
    # Защита от спама: один отзыв на бронь
    existing = await storage.get_review_by_booking(booking_id)
    if existing:
        await callback.answer("Вы уже оставляли отзыв", show_alert=True)
        return
    # Низкая оценка 1-3 — не просим публичный текст, благодарим и уведомляем владельца
    if rating <= 3:
        # сохраняем оценку без текста, с именем клиента
        client_name = callback.from_user.first_name or callback.from_user.username or ""
        saved = await storage.save_review(booking_id, callback.from_user.id, rating, "", client_name=client_name)
        if saved:
            try:
                await callback.message.edit_text(f"{E.CHECK} Спасибо за обратную связь! {E.BOT}\n\nМы учтём ваш отзыв.", reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
            except Exception:
                await callback.message.answer(f"{E.CHECK} Спасибо за обратную связь! {E.BOT}", reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
            # уведомить владельца в служебный чат для внутреннего разбора (не для публикации)
            try:
                booking = await storage.get_booking_with_user(booking_id)
                if booking:
                    low_text = f"{E.INFO} Низкая оценка {rating}/5 {E.BOT}\n{booking_id}: {html.escape(booking.get('name',''))} — {html.escape(booking.get('service',''))} {keyboards._format_date(booking['date'])} {booking['time']}\nКлиент: {html.escape(client_name)}"
                    # используем notify_admins если есть bot, иначе лог
                    try:
                        await notify_admins(callback.bot, low_text)
                    except Exception:
                        logger.info(f"low rating {rating} for {booking_id}")
            except Exception as e:
                logger.warning(f"low rating notify failed: {e}")
        else:
            await callback.answer("Вы уже оставляли отзыв", show_alert=True)
            return
        await state.clear()
        await callback.answer()
        return
    # Высокая оценка 4-5 — просим текст
    await state.update_data(review_booking_id=booking_id, review_rating=rating)
    await state.set_state(BookingStates.enter_review_comment)
    stars = f"{E.GIFT}" * rating
    text = f"Спасибо за оценку! {stars} {E.BOT}\n\n{E.PAPERCLIP} Хочешь оставить комментарий? Напиши пару слов о впечатлениях или нажми «Пропустить»."
    await _safe_edit(callback.message, text, reply_markup=keyboards.skip_comment_kb(), parse_mode="HTML")
    await callback.answer()

@router.message(BookingStates.enter_review_comment)
async def handle_review_comment(message: Message, state: FSMContext):
    if not message.text or not message.text.strip():
        await message.answer(f"{E.CROSS} Пожалуйста, введи комментарий текстом или нажми «Пропустить».", parse_mode="HTML")
        return
    comment = message.text.strip()
    if len(comment) > 500:
        await message.answer(f"{E.CROSS} Комментарий слишком длинный. Максимум 500 символов.", parse_mode="HTML")
        return
    data = await state.get_data()
    booking_id = data.get("review_booking_id")
    rating = data.get("review_rating")
    if not booking_id or not rating:
        await message.answer(f"{E.CROSS} Ошибка. Попробуй заново.", parse_mode="HTML")
        await state.clear()
        return
    client_name = message.from_user.first_name or message.from_user.username or ""
    saved = await storage.save_review(booking_id, message.from_user.id, rating, comment, client_name=client_name)
    if saved:
        await message.answer(f"{E.CHECK} Спасибо за отзыв! {E.BOT}\n\n{E.GIFT} Оценка: {rating}/5\n{E.PAPERCLIP} {html.escape(comment)}", reply_markup=keyboards.back_to_main_kb(), parse_mode="HTML")
    else:
        await message.answer(f"{E.INFO} Ты уже оставлял отзыв на эту бронь.", reply_markup=keyboards.back_to_main_kb())
    await state.clear()

@router.callback_query(F.data == "skip_comment")
async def cb_skip_comment(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    booking_id = data.get("review_booking_id")
    rating = data.get("review_rating")
    if not booking_id or not rating:
        await callback.answer(f"{E.CROSS} Ошибка", show_alert=True)
        return
    client_name = callback.from_user.first_name or callback.from_user.username or ""
    saved = await storage.save_review(booking_id, callback.from_user.id, rating, "", client_name=client_name)
    if saved:
        try:
            await callback.message.edit_text(f"{E.CHECK} Спасибо за оценку! {E.GIFT} {rating}/5 {E.BOT}", reply_markup=keyboards.back_to_main_kb())
        except Exception:
            await callback.message.answer(f"{E.CHECK} Спасибо за оценку! {E.GIFT} {rating}/5 {E.BOT}", reply_markup=keyboards.back_to_main_kb())
    else:
        try:
            await callback.message.edit_text(f"{E.INFO} Ты уже оставлял отзыв на эту бронь.", reply_markup=keyboards.back_to_main_kb())
        except Exception:
            await callback.message.answer(f"{E.INFO} Ты уже оставлял отзыв на эту бронь.", reply_markup=keyboards.back_to_main_kb())
    await state.clear()
    await callback.answer()
