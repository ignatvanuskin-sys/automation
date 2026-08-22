import messages
import config
from datetime import datetime
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from emoji_config import I

def _safe_cb(prefix: str, value: str, max_bytes: int = 62) -> str:
    available = max_bytes - len(prefix.encode('utf-8'))
    if available <= 0:
        return prefix[:max_bytes]
    encoded = value.encode('utf-8')
    if len(encoded) <= available:
        return prefix + value
    truncated = encoded[:available].decode('utf-8', errors='ignore')
    return prefix + truncated

def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Забронировать", callback_data="book", icon_custom_emoji_id=I.BOT),
            InlineKeyboardButton(text="Мои брони", callback_data="my_bookings", icon_custom_emoji_id=I.FILE),
        ],
        [
            InlineKeyboardButton(text="Активности и цены", callback_data="prices", icon_custom_emoji_id=I.CHART_STAT),
            InlineKeyboardButton(text="Галерея", callback_data="portfolio", icon_custom_emoji_id=I.PHOTO),
        ],
        [
            InlineKeyboardButton(text="Контакты", callback_data="contacts", icon_custom_emoji_id=I.PIN),
            InlineKeyboardButton(text="О клубе", callback_data="about_master", icon_custom_emoji_id=I.INFO),
        ],
    ])

async def services_kb(back: str = "main_menu") -> InlineKeyboardMarkup:
    items = list(config.SERVICES.items())
    buttons = []
    for i in range(0, len(items), 2):
        row = []
        for name, price in items[i:i+2]:
            info = config.ACTIVITIES.get(name, {})
            icon = I.VR if "Хоррор" in name else I.BOT if "Шутер" in name else I.PEOPLE if "Команд" in name else I.PARTY if "День" in name else I.TAG
            label = name
            if isinstance(price, int):
                label = f"{name} — {price}₸"
            if len(label.encode("utf-8")) > 60:
                label = label[:28] + "…"
            row.append(InlineKeyboardButton(text=label, callback_data=_safe_cb("service:", name), icon_custom_emoji_id=icon))
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="Назад", callback_data=back, icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def activities_kb(back: str = "main_menu") -> InlineKeyboardMarkup:
    return await services_kb(back)

def _format_date(date_str: str) -> str:
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        weekday = messages.WEEKDAYS[d.weekday()]
        month = messages.MONTHS[d.month - 1]
        return f"{weekday}, {d.day} {month}"
    except Exception:
        return date_str

def dates_kb(dates: list[str], back: str = "back_to_service") -> InlineKeyboardMarkup:
    buttons = []
    for i in range(0, len(dates), 2):
        row = []
        for d in dates[i:i+2]:
            row.append(InlineKeyboardButton(text=_format_date(d), callback_data=f"date:{d}", icon_custom_emoji_id=I.CALENDAR))
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="Назад", callback_data=back, icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def time_slots_kb(slots: dict[str, str], back: str = "back_to_date") -> InlineKeyboardMarkup:
    buttons = []
    free_slots = [(time_str, status) for time_str, status in slots.items() if status == "free"]
    if not free_slots:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Нет свободных слотов", callback_data="no_slots", icon_custom_emoji_id=I.INFO)],
            [InlineKeyboardButton(text="Лист ожидания", callback_data="go_to_waitlist", icon_custom_emoji_id=I.CLOCK)],
            [InlineKeyboardButton(text="Назад", callback_data=back, icon_custom_emoji_id=I.BACK)]
        ])
    for i in range(0, len(free_slots), 4):
        row = []
        for time_str, status in free_slots[i:i+4]:
            row.append(InlineKeyboardButton(text=time_str, callback_data=f"time:{time_str}", icon_custom_emoji_id=I.CLOCK))
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="Назад", callback_data=back, icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def players_kb(activity_name: str) -> InlineKeyboardMarkup:
    info = config.ACTIVITIES.get(activity_name, {})
    min_p = info.get("min_players", 1)
    max_p = info.get("max_players", 6)
    buttons = []
    row = []
    for n in range(min_p, max_p + 1):
        row.append(InlineKeyboardButton(text=str(n), callback_data=f"players:{n}", icon_custom_emoji_id=I.PEOPLE))
        if len(row) == 4:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="back_to_service", icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def confirm_booking_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Подтвердить", callback_data="confirm_booking", icon_custom_emoji_id=I.CHECK),
            InlineKeyboardButton(text="Изменить", callback_data="back_to_service", icon_custom_emoji_id=I.PENCIL),
        ],
        [InlineKeyboardButton(text="Отмена", callback_data="cancel_booking", icon_custom_emoji_id=I.CROSS)],
    ])

def back_to_main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)],
    ])

def booking_success_kb(booking_id: str = None) -> InlineKeyboardMarkup:
    buttons = []
    if booking_id:
        buttons.append([
            InlineKeyboardButton(text="Отменить", callback_data=f"ask_cancel:{booking_id}", icon_custom_emoji_id=I.CROSS),
            InlineKeyboardButton(text="Мои брони", callback_data="my_bookings", icon_custom_emoji_id=I.FILE),
        ])
    buttons.append([InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def bookings_list_kb(bookings: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for b in bookings:
        date_str = _format_date(b["date"])
        buttons.append([InlineKeyboardButton(
            text=f"{date_str} {b['time']} — {b['service']}",
            callback_data=f"booking_detail:{b['id']}", icon_custom_emoji_id=I.CALENDAR
        )])
    buttons.append([InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def booking_detail_kb(booking_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Отменить", callback_data=f"ask_cancel:{booking_id}", icon_custom_emoji_id=I.CROSS),
            InlineKeyboardButton(text="Мои брони", callback_data="my_bookings", icon_custom_emoji_id=I.FILE),
        ],
        [InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)],
    ])

def confirm_cancel_kb(booking_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Да, отменить", callback_data=f"confirm_cancel:{booking_id}", icon_custom_emoji_id=I.CHECK),
            InlineKeyboardButton(text="Нет, вернуться", callback_data=f"booking_detail:{booking_id}", icon_custom_emoji_id=I.BACK),
        ],
    ])

def phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="Поделиться номером", request_contact=True)],
    ], resize_keyboard=True, one_time_keyboard=True)

def review_kb(booking_id: str) -> InlineKeyboardMarkup:
    labels = ["1", "2", "3", "4", "5"]
    row = [InlineKeyboardButton(text=label, callback_data=f"review:{booking_id}:{i}", icon_custom_emoji_id=I.GIFT)
           for i, label in enumerate(labels, start=1)]
    return InlineKeyboardMarkup(inline_keyboard=[row])

def remind_kb(booking_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Приду", callback_data=f"remind_confirm:{booking_id}", icon_custom_emoji_id=I.CHECK),
            InlineKeyboardButton(text="Отменить", callback_data=f"remind_cancel:{booking_id}", icon_custom_emoji_id=I.CROSS),
        ],
    ])

def remind_cancel_kb(booking_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Отменить бронь", callback_data=f"remind_cancel:{booking_id}", icon_custom_emoji_id=I.CROSS)],
    ])

def remind_2h_kb(booking_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Буду!", callback_data=f"remind_confirm:{booking_id}", icon_custom_emoji_id=I.CHECK)],
    ])

def skip_comment_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Пропустить", callback_data="skip_comment", icon_custom_emoji_id=I.DOWN)],
    ])

def cancel_bookings_kb(bookings: list) -> InlineKeyboardMarkup:
    buttons = []
    for b in bookings:
        date_str = _format_date(b['date'])
        label = f"{date_str} {b['time']} — {b['service'][:12]}"
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"cancel_book:{b['id']}", icon_custom_emoji_id=I.CALENDAR)])
    buttons.append([InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def portfolio_kb(photo_id: int, has_prev: bool, has_next: bool, links: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    nav_row = []
    if has_prev:
        nav_row.append(InlineKeyboardButton(text="Назад", callback_data=f"portfolio_page:{photo_id - 1}", icon_custom_emoji_id=I.BACK))
    if has_next:
        nav_row.append(InlineKeyboardButton(text="Далее", callback_data=f"portfolio_page:{photo_id + 1}", icon_custom_emoji_id=I.DOWN))
    if nav_row:
        rows.append(nav_row)
    for i in range(0, len(links), 2):
        row = []
        for link in links[i:i+2]:
            row.append(InlineKeyboardButton(text=link["platform"], url=link["url"]))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def portfolio_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Добавить фото", callback_data="admin_add_portfolio_photo", icon_custom_emoji_id=I.PHOTO),
            InlineKeyboardButton(text="Удалить фото", callback_data="admin_delete_portfolio_photo", icon_custom_emoji_id=I.TRASH),
        ],
        [InlineKeyboardButton(text="Назад", callback_data="admin", icon_custom_emoji_id=I.BACK)],
    ])

def portfolio_delete_list_kb(photos: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for p in photos:
        caption = p.get("caption") or "без подписи"
        caption = caption[:30] + "…" if len(caption) > 30 else caption
        buttons.append([InlineKeyboardButton(
            text=f"#{p['id']} — {caption}",
            callback_data=f"admin_confirm_delete_photo:{p['id']}", icon_custom_emoji_id=I.TRASH
        )])
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="admin_portfolio", icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def social_links_admin_kb(links: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for link in links:
        platform = link["platform"][:20]
        buttons.append([InlineKeyboardButton(
            text=f"{platform}",
            callback_data=f"admin_delete_social_link:{link['id']}", icon_custom_emoji_id=I.LINK
        )])
    buttons.append([
        InlineKeyboardButton(text="Добавить", callback_data="admin_add_social_link", icon_custom_emoji_id=I.TEXT_ADD),
        InlineKeyboardButton(text="Назад", callback_data="admin", icon_custom_emoji_id=I.BACK),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def confirm_delete_photo_kb(photo_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Да, удалить", callback_data=f"admin_delete_photo_confirm:{photo_id}", icon_custom_emoji_id=I.CHECK),
            InlineKeyboardButton(text="Отмена", callback_data="admin_portfolio", icon_custom_emoji_id=I.BACK),
        ],
    ])

def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Брони", callback_data="admin_bookings", icon_custom_emoji_id=I.FILE),
            InlineKeyboardButton(text="Активности", callback_data="admin_services", icon_custom_emoji_id=I.BOT),
        ],
        [
            InlineKeyboardButton(text="Галерея", callback_data="admin_portfolio", icon_custom_emoji_id=I.PHOTO),
            InlineKeyboardButton(text="Соц.сети", callback_data="admin_social_links", icon_custom_emoji_id=I.LINK),
        ],
        [
            InlineKeyboardButton(text="Настройки", callback_data="admin_settings", icon_custom_emoji_id=I.SETTINGS),
            InlineKeyboardButton(text="Экспорт CSV", callback_data="admin_export", icon_custom_emoji_id=I.DOWNLOAD),
        ],
        [
            InlineKeyboardButton(text="Статистика", callback_data="admin_stats", icon_custom_emoji_id=I.CHART_STAT),
            InlineKeyboardButton(text="Рассылка", callback_data="admin_broadcast", icon_custom_emoji_id=I.MEGAPHONE),
        ],
        [InlineKeyboardButton(text="Аудит", callback_data="admin_audit", icon_custom_emoji_id=I.FILE)],
        [InlineKeyboardButton(text="Блокировки", callback_data="admin_unavailable", icon_custom_emoji_id=I.LOCK_CLOSED)],
        [InlineKeyboardButton(text="В меню", callback_data="main_menu", icon_custom_emoji_id=I.HOME)],
    ])

def admin_services_kb() -> InlineKeyboardMarkup:
    buttons = []
    service_items = list(config.ACTIVITIES.items())
    for i in range(0, len(service_items), 2):
        row = []
        for name, info in service_items[i:i+2]:
            display = name[:18] + "…" if len(name.encode("utf-8")) > 38 else name
            row.append(InlineKeyboardButton(
                text=display,
                callback_data=f"admin_service_detail:{name}", icon_custom_emoji_id=I.TAG
            ))
        buttons.append(row)
    buttons.append([
        InlineKeyboardButton(text="Добавить активность", callback_data="admin_add_service", icon_custom_emoji_id=I.TEXT_ADD),
        InlineKeyboardButton(text="Назад", callback_data="admin", icon_custom_emoji_id=I.BACK),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def admin_service_detail_kb(name: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Редактировать", callback_data=_safe_cb("admin_edit_service:", name), icon_custom_emoji_id=I.PENCIL),
            InlineKeyboardButton(text="Удалить", callback_data=_safe_cb("admin_remove_service:", name), icon_custom_emoji_id=I.TRASH),
        ],
        [InlineKeyboardButton(text="Назад", callback_data="admin_services", icon_custom_emoji_id=I.BACK)],
    ])

def admin_unavailable_kb(periods: list[dict]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="Добавить блокировку", callback_data="admin_add_unavailable", icon_custom_emoji_id=I.TEXT_ADD)]]
    for period in periods[:10]:
        label = f"Удалить #{period['id']}"
        rows.append([InlineKeyboardButton(text=label[:40], callback_data=f"admin_delete_unavailable:{period['id']}", icon_custom_emoji_id=I.TRASH)])
    rows.append([InlineKeyboardButton(text="Назад", callback_data="admin", icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def admin_settings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Адрес", callback_data="admin_change_address", icon_custom_emoji_id=I.PIN),
            InlineKeyboardButton(text="Телефон", callback_data="admin_change_phone", icon_custom_emoji_id=I.PROFILE),
        ],
        [
            InlineKeyboardButton(text="Часы работы", callback_data="admin_change_hours", icon_custom_emoji_id=I.CLOCK),
            InlineKeyboardButton(text="Название", callback_data="admin_change_salon_name", icon_custom_emoji_id=I.TAG),
        ],
        [
            InlineKeyboardButton(text="Имя площадки", callback_data="admin_change_master_name", icon_custom_emoji_id=I.PROFILE),
            InlineKeyboardButton(text="Описание", callback_data="admin_change_master_desc", icon_custom_emoji_id=I.WRITE),
        ],
        [
            InlineKeyboardButton(text="Опыт", callback_data="admin_change_master_exp", icon_custom_emoji_id=I.GIFT),
            InlineKeyboardButton(text="Назад", callback_data="admin", icon_custom_emoji_id=I.BACK),
        ],
    ])

def admin_cancel_booking_kb(booking_id: str, telegram_id: int | None = None, user_blocked: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="Отменить", callback_data=f"admin_pre_cancel:{booking_id}", icon_custom_emoji_id=I.CROSS),
            InlineKeyboardButton(text="Завершить", callback_data=f"admin_complete_booking:{booking_id}", icon_custom_emoji_id=I.CHECK),
        ],
    ]
    if telegram_id:
        action = "unblock" if user_blocked else "block"
        text = "Разблокировать" if user_blocked else "Заблокировать"
        icon = I.LOCK_OPEN if user_blocked else I.LOCK_CLOSED
        rows.append([InlineKeyboardButton(text=text, callback_data=f"admin_user_block:{telegram_id}:{action}:{booking_id}", icon_custom_emoji_id=icon)])
    rows.append([InlineKeyboardButton(text="Назад", callback_data="admin_bookings", icon_custom_emoji_id=I.BACK)])
    return InlineKeyboardMarkup(inline_keyboard=rows)
