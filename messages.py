import html as html_module
from emoji_config import E

def welcome_text(name: str) -> str:
    return (
        f"{E.BOT} <b>Добро пожаловать в {html_module.escape(name)}!</b> {E.EYE}\n\n"
        f"{E.VR} Погрузись в виртуальные миры — шутеры, хорроры и командные миссии!\n"
        f"{E.CODE} Бронируй слот за пару кликов и приходи играть.\n\n"
        "Выбери действие:"
    )

MAIN_MENU_TEXT = f"{E.BOT} <b>Portal VR — главное меню</b> {E.EYE}\n\nВыбери действие:"

CHOOSE_ACTIVITY = (
    f"{E.VR} <b>Шаг 1 из 5 — Выбор активности</b> {E.VR}\n\n"
    "Выбери формат игры:"
)

def activity_selected(activity_name: str, price: int, duration_minutes: int, players_info: str = "") -> str:
    duration_line = f"{E.CLOCK} Длительность: {duration_minutes} мин\n" if duration_minutes else ""
    players_line = f"{E.PEOPLE} Участники: {players_info}\n" if players_info else ""
    return (
        f"{E.CHECK} <b>Выбрано:</b> {html_module.escape(activity_name)}\n"
        f"{E.COIN} {price:,} ₸\n".replace(",", " ") +
        f"{duration_line}"
        f"{players_line}\n"
        f"<b>Шаг 2 — Количество игроков</b>\n\n" if players_info else
        f"<b>Шаг 2 из 4 — Дата</b>\n\n"
        "Выбери удобный день:"
    )

CHOOSE_PLAYERS = (
    f"{E.PEOPLE} <b>Сколько вас будет?</b> {E.BOT}\n\n"
    "Введи количество участников числом (например: 4).\n"
    "Или выбери быстрые кнопки ниже:"
)

CHOOSE_DATE = (
    f"{E.CALENDAR} <b>Шаг 3 из 4 — Дата</b> {E.CODE}\n\n"
    "Выбери удобный день (ближайшие 7 дней):"
)

def date_selected(date_formatted: str) -> str:
    return (
        f"{E.CHECK} <b>Дата:</b> {date_formatted}\n\n"
        f"<b>Шаг 4 из 4 — Время</b> {E.EYE}\n\n"
        "Выбери свободный слот:"
    )

CHOOSE_TIME = (
    f"{E.CLOCK} <b>Шаг 4 из 4 — Время</b> {E.BOT}\n\n"
    "Выбери свободный слот:"
)

ENTER_NAME = (
    f"{E.PROFILE} <b>Твоё имя</b>\n\n"
    "Как к тебе обращаться?"
)

BOOKING_CONFIRM = (
    f"{E.FILE} <b>Подтверди бронирование</b> {E.BOT}\n\n"
    f"{E.PROFILE} <b>Имя:</b> {{name}}\n"
    f"{E.VR} <b>Активность:</b> {{activity}}\n"
    f"{E.PEOPLE} <b>Игроков:</b> {{players}}\n"
    f"{E.CALENDAR} <b>Дата:</b> {{date}}\n"
    f"{E.CLOCK} <b>Время:</b> {{time}}\n"
    f"{E.CLOCK} <b>Длительность:</b> {{duration}}\n"
    f"{E.COIN} <b>К оплате:</b> {{price}} ₸\n\n"
    "Всё верно?"
)

BOOKING_CONFIRMED = (
    f"{E.CHECK} <b>Бронь подтверждена!</b> {E.PARTY}\n\n"
    f"{E.CALENDAR} {{date}} в {{time}}\n"
    f"{E.VR} {{activity}} — {{price}} ₸\n"
    f"{E.PEOPLE} Игроков: {{players}}\n"
    f"{E.CLOCK} Длительность: {{duration}}\n\n"
    f"{E.PIN} {{address}}\n\n"
    "Напоминания:\n"
    "• За 24 часа до сеанса\n"
    "• За 2 часа до сеанса\n\n"
    f"Ждём тебя в Portal VR! {E.EYE} {E.CODE}"
)

BOOKING_CANCELLED = (
    f"{E.CROSS} <b>Бронь отменена</b>\n\n"
    f"Будем рады видеть снова — бронируй в любое время! {E.BOT}"
)

SLOT_BUSY = (
    f"{E.INFO} Это время уже занято.\n\n"
    "Выбери другой слот или встань в лист ожидания."
)

RATE_LIMIT = (
    f"{E.INFO} <b>Превышен лимит попыток.</b>\n\n"
    "Попробуй через 30 минут."
)

def max_bookings_reached_text() -> str:
    import config as _cfg
    return (
        f"{E.INFO} <b>У тебя уже {_cfg.MAX_ACTIVE_BOOKINGS} активных броней (максимум).</b>\n\n"
        "Просмотреть — «Мои брони».\n"
        "Отменить — «Мои брони» → выбери бронь → «Отменить»."
    )

ONE_ACTIVE_BOOKING = max_bookings_reached_text()
NO_ACTIVE_BOOKING = f"У тебя нет активных броней. {E.BOT}"

CONTACTS = (
    f"{E.PIN} <b>Контакты Portal VR</b> {E.EYE}\n\n"
    f"{E.PIN} <b>Адрес:</b>\n{{address}}\n\n"
    f"{E.PROFILE} <b>Телефон:</b>\n{{phone}}\n\n"
    f"{E.CLOCK} <b>Часы работы:</b>\n{{hours}}"
)

def about_venue_text() -> str:
    import config as _cfg
    return (
        f"{E.BOT} <b>{html_module.escape(_cfg.VENUE_NAME)}</b> {E.EYE}\n\n"
        f"{html_module.escape(_cfg.MASTER_DESCRIPTION)}\n\n"
        f"{E.PEOPLE} Форматы: одиночные и командные игры, праздники и корпоративы\n"
        f"{E.CLOCK} Сеансы от 60 до 120 мин\n"
        f"{E.PIN} {html_module.escape(_cfg.VENUE_ADDRESS)}\n"
        f"{E.PROFILE} {html_module.escape(_cfg.VENUE_PHONE)}\n"
        f"{E.CLOCK} {_cfg.VENUE_WORKING_HOURS}"
    )

def about_master_text() -> str:
    return about_venue_text()

def portfolio_empty_text() -> str:
    return (
        f"{E.PHOTO} <b>Галерея Portal VR</b> {E.BOT}\n\n"
        "Здесь пока нет фото.\n"
        f"Загляни позже — покажем атмосферу клуба! {E.EYE}\n\n"
        f"{E.LINK} Портфолио: https://dior-nu.vercel.app/"
    )

def portfolio_caption(photo_index: int, total: int, caption: str = "") -> str:
    text = f"{E.PHOTO} <b>Portal VR — галерея</b> ({photo_index}/{total}) {E.BOT}"
    if caption:
        text += f"\n\n{html_module.escape(caption)}"
    return text

REMINDER_24H = (
    f"{E.CLOCK} <b>Напоминание — завтра играем! {E.BOT}</b>\n\n"
    f"Завтра, {{date}}, в {{time}}\n"
    f"{E.VR} <b>Активность:</b> {{service}}\n\n"
    "Подтверди визит или отмени бронь:"
)

REMINDER_2H = (
    f"{E.BELL} <b>Скоро ждём вас на {{service}} в {{time}}! {E.VR}</b>\n\n"
    f"{E.PIN} Адрес: {{address}}\n"
    f"{E.CALENDAR} Дата: <b>{{date}}</b>\n\n"
    f"Подтверди присутствие — ждём тебя! {E.CODE}\n\n"
    f"{E.INFO} <i>Если планы изменились — зайди в «Мои брони».</i>"
)

CANCEL_LAST_MINUTE_ADMIN = (
    f"{E.INFO} <b>Отмена за 2 часа — слот свободен! {E.BOT}</b>\n\n"
    f"{E.PROFILE} <b>Клиент:</b> {{name}}\n"
    f"{E.CALENDAR} <b>Дата:</b> {{date}}\n"
    f"{E.CLOCK} <b>Время:</b> {{time}}\n"
    f"{E.VR} <b>Активность:</b> {{service}}\n\n"
    "Можно предложить это время другому игроку."
)

REQUEST_REVIEW = (
    f"{E.GIFT} <b>Как прошла игра? {E.VR}</b>\n\n"
    f"{E.CALENDAR} <b>Дата:</b> {{date}}\n\n"
    "Оцени впечатления:"
)

LOYALTY_REWARD = (
    f"{E.GIFT} <b>Бонус лояльности! {E.BOT}</b>\n\n"
    "Это твой {visit}-й визит!\n\n"
    f"{E.GIFT} <b>Скидка {{discount}}%</b> на следующий сеанс — скажи при бронировании."
)

REFERRAL_WELCOME = f"{E.TEXT_ADD} Ты пришёл по реферальной ссылке {{code}}! {E.BOT}"
REFERRAL_BONUS_MSG = f"{E.GIFT} Начислено {{bonus}} бонусов за приглашение! {E.EYE}"

WAITLIST_OFFER = (
    f"{E.GIFT} <b>Слот освободился! {E.BOT}</b>\n\n"
    f"{E.CALENDAR} <b>Дата:</b> {{date}}\n"
    f"{E.CLOCK} <b>Время:</b> {{time}}\n\n"
    "Хочешь забронировать?"
)

WAITLIST_ADDED = (
    f"{E.CHECK} <b>Ты в листе ожидания</b> {E.CLOCK}\n\n"
    f"{E.CALENDAR} <b>Дата:</b> {{date}}\n"
    f"{E.CLOCK} <b>Время:</b> {{time}}\n\n"
    f"Уведомим, если время освободится. {E.BOT}"
)

ERROR = (
    f"{E.CROSS} Что-то пошло не так.\n"
    f"{E.RELOAD} Попробуй ещё раз или обратись к администратору."
)

CANCELLED_SUCCESS = (
    f"{E.CHECK} <b>Бронь отменена</b>\n\n"
    f"{E.TAG} ID: <code>{{booking_id}}</code>"
)

ADMIN_BOOKING_NOTIFY = (
    f"{E.TEXT_ADD} <b>Новая бронь Portal VR {E.BOT}</b>\n\n"
    f"{E.PROFILE} <b>Клиент:</b> {{name}}\n"
    f"{E.VR} <b>Активность:</b> {{service}}\n"
    f"{E.PEOPLE} <b>Игроков:</b> {{players}}\n"
    f"{E.CALENDAR} <b>Дата:</b> {{date}}\n"
    f"{E.CLOCK} <b>Время:</b> {{time}}\n"
    f"{E.COIN} <b>К оплате:</b> {{price:,}} ₸".replace(",", " ")
)

ADMIN_CANCEL_NOTIFY = (
    f"{E.CROSS} <b>Отмена брони Portal VR</b>\n\n"
    f"{E.TAG} ID: <code>{{booking_id}}</code>\n"
    "Отменена клиентом."
)

ADMIN_STATS = (
    f"{E.CHART_STAT} <b>Статистика Portal VR</b>\n\n"
    f"{E.FILE} <b>Всего:</b> {{total}}\n"
    f"{E.CHECK} <b>Активных:</b> {{active}}\n"
    f"{E.CROSS} <b>Отменённых:</b> {{cancelled}}\n"
    f"{E.CHECK} <b>Завершённых:</b> {{completed}}\n\n"
    f"{E.COIN} <b>Выручка:</b> {{revenue}} ₸"
)

ADMIN_EXPORT = f"{E.CHECK} Экспорт завершён. Файл: <code>{{filename}}</code>"
ADMIN_ONLY = f"{E.LOCK_CLOSED} Команда доступна только администратору."

def get_about_text() -> str:
    import config as _cfg
    return (
        f"{E.BOT} <b>{_cfg.VENUE_NAME}</b> {E.EYE}\n\n"
        f"{E.PIN} {_cfg.VENUE_ADDRESS}\n"
        f"{E.PROFILE} {_cfg.VENUE_PHONE}\n"
        f"{E.CLOCK} {_cfg.VENUE_WORKING_HOURS}"
    )

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]

ADMIN_SERVICE_LIST = "Активности:\n\n{services}"
ADMIN_SERVICE_ADDED = "Активность {name} добавлена ({price} ₸)."
ADMIN_SERVICE_REMOVED = "Активность {name} удалена."
ADMIN_SERVICE_UPDATED = "Активность {name} обновлена ({price} ₸)."
ADMIN_SERVICE_NOT_FOUND = "Активность {name} не найдена."
ADMIN_ADD_SERVICE_PROMPT = "Добавление активности\n\nФормат: Название, цена, длительность_мин, тип(single/group), мин_игроков, макс_игроков\nПример: VR Шутер, 5000, 60, single, 1, 2"
ADMIN_EDIT_SERVICE_PROMPT = "Редактирование активности\n\nФормат: Название, цена, длительность_мин, тип(single/group), мин_игроков, макс_игроков\nПример: Командная игра, 12000, 90, group, 2, 6"
ADMIN_REMOVE_SERVICE_PROMPT = "Выбери активность для удаления:"
ADMIN_SETTINGS = "Настройки Portal VR\n\nАдрес: {address}\nТелефон: {phone}\nЧасы: {hours}\nПлощадка: {master}"
ADMIN_CHANGE_ADDRESS_PROMPT = "Введи новый адрес Portal VR:"
ADMIN_CHANGE_PHONE_PROMPT = "Введи новый телефон:"
ADMIN_CHANGE_HOURS_PROMPT = "Часы работы (пример: Ежедневно: 10:00-22:00):"
ADMIN_CHANGE_SLOTS_PROMPT = "Слоты через запятую (10:00, 10:30, 11:00):"
ADMIN_SETTINGS_UPDATED = "Настройки обновлены."
ADMIN_STATS_DETAILED = (
    "Статистика Portal VR\n\nВсего: {total}\nАктивных: {active}\n"
    "Отменённых: {cancelled}\nЗавершённых: {completed}\nВыручка: {revenue} ₸\n\n"
    "По дням:\n{by_day}\nПо активностям:\n{by_service}"
)
ADMIN_STATS_BY_DAY = "  • {date}: {count} броней\n"
ADMIN_STATS_BY_SERVICE = "  • {name}: {count} броней, {revenue} ₸\n"
ADMIN_BOOKING_CANCEL = "Бронь {booking_id} отменена администратором."
ADMIN_BOOKING_COMPLETE = "Бронь {booking_id} завершена."
ADMIN_BOOKING_LIST = "Брони:\n\n{bookings}"
ADMIN_BOOKING_LIST_LINE = "• {id}: {date} {time} — {name} ({service}) [{status}]\n"
ADMIN_WAITLIST = "Лист ожидания:\n\n{waitlist}"
ADMIN_WAITLIST_LINE = "• {name}: {date} {time} — {service} [{status}]\n"
ADMIN_LOYALTY_LIST = "Программа лояльности:\n\n{loyalty}"
ADMIN_LOYALTY_LINE = "• {name}: визитов {visits}, бонусов {bonuses}\n"
ADMIN_REVIEWS_LIST = "Отзывы:\n\n{reviews}"
ADMIN_REVIEWS_LINE = "• {booking_id}: {rating}/5 ({date})\n"
ADMIN_REFERRALS_LIST = "Рефералы:\n\n{referrals}"
ADMIN_REFERRALS_LINE = "• {referrer_id} → {referred_id} ({date})\n"

ADMIN_PORTFOLO_INTRO = (
    f"{E.PHOTO} <b>Управление галереей Portal VR</b> {E.BOT}\n\n"
    "Добавляй фото зоны, игр и атмосферы."
)
ADMIN_PORTFOLIO_ADD_PROMPT = (
    f"{E.PHOTO} <b>Добавление фото</b>\n\n"
    "Отправь фото. Можно добавить подпись."
)
ADMIN_PORTFOLIO_DELETE_EMPTY = "В галерее пока нет фото для удаления."
ADMIN_PORTFOLIO_DELETE_CONFIRM = "Удалить фото #{photo_id}? Это действие нельзя отменить."
ADMIN_PORTFOLIO_DELETED = "Фото #{photo_id} удалено."
ADMIN_SOCIAL_LINKS_INTRO = (
    f"{E.LINK} <b>Социальные сети Portal VR</b>\n\n"
    "Добавляй ссылки на Instagram, TikTok, Telegram и т.п."
)
ADMIN_SOCIAL_ADD_PROMPT = (
    "Добавление ссылки\n\n"
    "Формат: Название, URL\n"
    "Пример: Instagram, https://instagram.com/portal_vr"
)
ADMIN_SOCIAL_LINK_DELETED = "Ссылка удалена."

BACK_BUTTON = f"{E.BACK} Назад"
CONFIRM_BUTTON = f"{E.CHECK} Подтвердить"
CANCEL_BUTTON = f"{E.CROSS} Отменить"
YES_BUTTON = f"{E.CHECK} Приду"
NO_BUTTON = f"{E.CROSS} Отменить бронь"
PHONE_BUTTON = f"{E.PROFILE} Поделиться номером"
CALL_BUTTON = f"{E.PROFILE} Позвонить"

INVITE_FRIEND = (
    f"{E.GIFT} <b>Пригласи друзей в Portal VR — получи бонусы! {E.BOT}</b>\n\n"
    "Поделись персональной ссылкой:\n"
    "<code>{link}</code>\n\n"
    f"{E.FILE} <b>Как это работает:</b>\n"
    "• Друг переходит по ссылке и открывает бота\n"
    "• Ты получаешь <b>{bonus} бонусов</b>\n"
    "• Бонусы — скидка на следующую игру {E.EYE}\n\n"
    f"{E.CHART_STAT} <b>Твоя статистика:</b>\n"
    "• Приглашено друзей: <b>{count}</b>\n"
    "• Баланс бонусов: <b>{bonuses}</b>\n\n"
    f"{E.INFO} <i>Ссылка уникальна — не меняется.</i>\n"
    "Поделись в чате или соцсетях!"
)

INVITE_FRIEND_SHARE = (
    f"{E.BOT} Я играю в <b>{{name}}</b> {E.EYE}!\n\n"
    f"{E.VR} Виртуальная реальность — полное погружение!\n"
    "Бронируй и получи бонусы!\n\n"
    "{link}"
)
