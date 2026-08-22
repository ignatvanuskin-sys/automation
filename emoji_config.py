"""
Portal VR — премиум эмодзи (только custom, без обычных unicode)

Все эмодзи — только через <tg-emoji> или icon_custom_emoji_id.
USE_PREMIUM_EMOJI включён по умолчанию, fallback отключён.
"""

import os

def _env_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}

# В Portal VR премиум включён всегда (требование задачи)
USE_PREMIUM_EMOJI = _env_bool("USE_PREMIUM_EMOJI", True)

CUSTOM_EMOJIS = {
    # Из списка заказчика
    "⚙️": "5870982283724328568",
    "⚙":  "5870982283724328568",
    "👤": "5870994129244131212",  # Профиль
    "👥": "5870772616305839506",
    "📁": "5870528606328852614",
    "🙂": "5870764288364252592",
    "📊": "5870930636742595124",  # Рост график (используем один id для 📊)
    "🏘": "5873147866364514353",
    "🔒": "6037249452824072506",
    "🔓": "6037496202990194718",
    "📣": "6039422865189638057",
    "✅": "5870633910337015697",
    "❌": "5870657884844462243",
    "🖋": "5870676941614354370",
    "🗑": "5870875489362513438",
    "📰": "5893057118545646106",
    "📎": "6039451237743595514",
    "🔗": "5769289093221454192",
    "ℹ️": "6028435952299413210",
    "ℹ":  "6028435952299413210",
    "🤖": "6030400221232501136",
    "👁": "6037397706505195857",
    "⬆": "5963103826075456248",
    "⬆️": "5963103826075456248",
    "⬇": "6039802767931871481",
    "⬇️": "6039802767931871481",
    "🔔": "6039486778597970865",
    "🎁": "6032644646587338669",
    "⏰": "5983150113483134607",
    "🎉": "6041731551845159060",
    "✍": "5870753782874246579",
    "✍️": "5870753782874246579",
    "🖼": "6035128606563241721",
    "🖼️": "6035128606563241721",
    "📍": "6042011682497106307",
    "👛": "5769126056262898415",
    "📦": "5884479287171485878",
    "👾": "5260752406890711732",
    "📅": "5890937706803894250",
    "🏷": "5886285355279193209",
    "🏷️": "5886285355279193209",
    "🕓": "5775896410780079073",
    "🖌": "6050679691004612757",
    "🖌️": "6050679691004612757",
    "🪙": "5904462880941545555",
    "🔨": "5940433880585605708",
    "🔄": "5345906554510012647",
    "◁": "5893057118545646106",  # Назад (используем тот же id что и 📰 вниз)
    # Доп. из списка (алиасы для одной иконки с разными смыслами)
    "📁_file": "5870528606328852614",
    "👤_check": "5891207662678317861",
    "👤_cross": "5893192487324880883",
    "📊_stat": "5870921681735781843",
    "👁_hidden": "6037243349675544634",
    "🪙_send": "5890848474563352982",
    "🏧": "5879814368572478751",
    "🔡": "5771851822897566479",
    "↔": "5778479949572738874",
    "🖌_brush": "6050679691004612757",
    "📦_apps": "5778672437122045013",
    "🔗_font": "5870801517140775623",
}

# Прямые id для icon_custom_emoji_id (без unicode)
ICON_IDS = {
    "settings": "5870982283724328568",
    "profile": "5870994129244131212",
    "people": "5870772616305839506",
    "person_check": "5891207662678317861",
    "person_cross": "5893192487324880883",
    "file": "5870528606328852614",
    "smile": "5870764288364252592",
    "chart_up": "5870930636742595124",
    "chart_stat": "5870921681735781843",
    "home": "5873147866364514353",
    "lock_closed": "6037249452824072506",
    "lock_open": "6037496202990194718",
    "megaphone": "6039422865189638057",
    "check": "5870633910337015697",
    "cross": "5870657884844462243",
    "pencil": "5870676941614354370",
    "trash": "5870875489362513438",
    "down": "5893057118545646106",
    "paperclip": "6039451237743595514",
    "link": "5769289093221454192",
    "info": "6028435952299413210",
    "bot": "6030400221232501136",
    "eye": "6037397706505195857",
    "eye_hidden": "6037243349675544634",
    "up": "5963103826075456248",
    "download": "6039802767931871481",
    "bell": "6039486778597970865",
    "gift": "6032644646587338669",
    "clock": "5983150113483134607",
    "party": "6041731551845159060",
    "font": "5870801517140775623",
    "write": "5870753782874246579",
    "photo": "6035128606563241721",
    "pin": "6042011682497106307",
    "wallet": "5769126056262898415",
    "box": "5884479287171485878",
    "vr": "5260752406890711732",
    "calendar": "5890937706803894250",
    "tag": "5886285355279193209",
    "time_past": "5775896410780079073",
    "apps": "5778672437122045013",
    "brush": "6050679691004612757",
    "text_add": "5771851822897566479",
    "size": "5778479949572738874",
    "coin": "5904462880941545555",
    "coin_send": "5890848474563352982",
    "coin_receive": "5879814368572478751",
    "code": "5940433880585605708",
    "reload": "5345906554510012647",
    "back": "5893057118545646106",
}

def emoji(unicode_emoji: str, fallback: bool = False) -> str:
    """
    Возвращает премиум <tg-emoji> без fallback на unicode.
    Если id не найден и fallback=False — возвращает пустую строку (требование: без обычных эмодзи).
    """
    if not USE_PREMIUM_EMOJI:
        # Даже если выключено — в Portal VR не возвращаем обычные
        fallback = False
    emoji_id = CUSTOM_EMOJIS.get(unicode_emoji)
    # Попробуем также алиасы без вариации
    if not emoji_id and unicode_emoji:
        base = unicode_emoji.replace("️", "")
        emoji_id = CUSTOM_EMOJIS.get(base)
    if emoji_id:
        return f'<tg-emoji emoji-id="{emoji_id}">{unicode_emoji}</tg-emoji>'
    return "" if not fallback else unicode_emoji

class E:
    """Премиум эмодзи для сообщений (<tg-emoji>). Никаких обычных unicode!"""
    SETTINGS = emoji("⚙️")
    PROFILE = emoji("👤")
    PEOPLE = emoji("👥")
    PERSON_CHECK = emoji("👤_check", fallback=False) or f'<tg-emoji emoji-id="5891207662678317861">👤</tg-emoji>'
    PERSON_CROSS = emoji("👤_cross", fallback=False) or f'<tg-emoji emoji-id="5893192487324880883">👤</tg-emoji>'
    FILE = emoji("📁")
    SMILE = emoji("🙂")
    CHART_UP = emoji("📊")
    CHART_STAT = f'<tg-emoji emoji-id="5870921681735781843">📊</tg-emoji>'
    HOME = emoji("🏘")
    LOCK_CLOSED = emoji("🔒")
    LOCK_OPEN = emoji("🔓")
    MEGAPHONE = emoji("📣")
    CHECK = emoji("✅")
    CROSS = emoji("❌")
    PENCIL = emoji("🖋")
    TRASH = emoji("🗑")
    DOWN = emoji("📰")
    PAPERCLIP = emoji("📎")
    LINK = emoji("🔗")
    INFO = emoji("ℹ️")
    BOT = emoji("🤖")
    EYE = emoji("👁")
    EYE_HIDDEN = f'<tg-emoji emoji-id="6037243349675544634">👁</tg-emoji>'
    UP = emoji("⬆")
    DOWNLOAD = emoji("⬇")
    BELL = emoji("🔔")
    GIFT = emoji("🎁")
    CLOCK = emoji("⏰")
    PARTY = emoji("🎉")
    FONT = f'<tg-emoji emoji-id="5870801517140775623">🔗</tg-emoji>'
    WRITE = emoji("✍")
    PHOTO = emoji("🖼")
    PIN = emoji("📍")
    WALLET = emoji("👛")
    BOX = emoji("📦")
    VR = emoji("👾")
    CALENDAR = emoji("📅")
    TAG = emoji("🏷")
    TIME_PAST = emoji("🕓")
    APPS = f'<tg-emoji emoji-id="5778672437122045013">📦</tg-emoji>'
    BRUSH = emoji("🖌")
    TEXT_ADD = f'<tg-emoji emoji-id="5771851822897566479">🔡</tg-emoji>'
    SIZE = f'<tg-emoji emoji-id="5778479949572738874">↔</tg-emoji>'
    COIN = emoji("🪙")
    COIN_SEND = f'<tg-emoji emoji-id="5890848474563352982">🪙</tg-emoji>'
    COIN_RECEIVE = f'<tg-emoji emoji-id="5879814368572478751">🏧</tg-emoji>'
    CODE = emoji("🔨")
    RELOAD = emoji("🔄")
    BACK = emoji("◁")
    # Алиасы для совместимости со старым кодом (но теперь премиум)
    BARBER = BOT
    MASTER = PROFILE
    USER = PROFILE
    HOUSES = HOME
    SCISSORS = BRUSH
    LIST = FILE
    LOCK = LOCK_CLOSED
    NOTE = WRITE
    CHART = CHART_STAT
    PEACH = CHART_UP
    MONEY = COIN
    LOCATION = PIN
    PIN_ = PIN
    PHONE = PROFILE
    PLUS = TEXT_ADD
    CAMERA = PHOTO
    SEARCH = EYE
    FOLDER = FILE
    ARTIST = BRUSH
    ARTIST_WOMAN = BRUSH
    PALETTE = BRUSH
    PLANE = UP
    WRITING = WRITE
    LIGHTNING = CODE
    HAND_STOP = LOCK_CLOSED
    POINT_DOWN = DOWN
    ARROW_DOWN = DOWN
    LABEL = TAG
    WOMAN = PROFILE
    EMPTY = DOWN
    BOOK = FILE
    WARNING = INFO
    EXCLAMATION = INFO
    CHECK_SMALL = CHECK
    CROSS_SMALL = CROSS
    STAR = GIFT
    CLAP = PARTY
    TARGET = PIN
    IDEA = INFO
    ID = TAG
    NUMBER = TAG
    COMMENT = PAPERCLIP
    TIMER = CLOCK
    CLOCK_9 = CLOCK
    PHONE_GESTURE = PROFILE
    MOBILE = PROFILE

class I:
    """ID для icon_custom_emoji_id в InlineKeyboardButton / ReplyKeyboard"""
    SETTINGS = "5870982283724328568"
    PROFILE = "5870994129244131212"
    PEOPLE = "5870772616305839506"
    PERSON_CHECK = "5891207662678317861"
    PERSON_CROSS = "5893192487324880883"
    FILE = "5870528606328852614"
    SMILE = "5870764288364252592"
    CHART_UP = "5870930636742595124"
    CHART_STAT = "5870921681735781843"
    HOME = "5873147866364514353"
    LOCK_CLOSED = "6037249452824072506"
    LOCK_OPEN = "6037496202990194718"
    MEGAPHONE = "6039422865189638057"
    CHECK = "5870633910337015697"
    CROSS = "5870657884844462243"
    PENCIL = "5870676941614354370"
    TRASH = "5870875489362513438"
    DOWN = "5893057118545646106"
    PAPERCLIP = "6039451237743595514"
    LINK = "5769289093221454192"
    INFO = "6028435952299413210"
    BOT = "6030400221232501136"
    EYE = "6037397706505195857"
    EYE_HIDDEN = "6037243349675544634"
    UP = "5963103826075456248"
    DOWNLOAD = "6039802767931871481"
    BELL = "6039486778597970865"
    GIFT = "6032644646587338669"
    CLOCK = "5983150113483134607"
    PARTY = "6041731551845159060"
    FONT = "5870801517140775623"
    WRITE = "5870753782874246579"
    PHOTO = "6035128606563241721"
    PIN = "6042011682497106307"
    WALLET = "5769126056262898415"
    BOX = "5884479287171485878"
    VR = "5260752406890711732"
    CALENDAR = "5890937706803894250"
    TAG = "5886285355279193209"
    TIME_PAST = "5775896410780079073"
    APPS = "5778672437122045013"
    BRUSH = "6050679691004612757"
    TEXT_ADD = "5771851822897566479"
    SIZE = "5778479949572738874"
    COIN = "5904462880941545555"
    COIN_SEND = "5890848474563352982"
    COIN_RECEIVE = "5879814368572478751"
    CODE = "5940433880585605708"
    RELOAD = "5345906554510012647"
    BACK = "5893057118545646106"

def check_emoji_config() -> dict:
    total = len(CUSTOM_EMOJIS)
    missing = sum(1 for v in CUSTOM_EMOJIS.values() if v == "ЗАМЕНИТЕ_НА_REAL_ID")
    configured = total - missing
    return {"total": total, "configured": configured, "missing": missing, "percent": round(configured / total * 100, 1) if total > 0 else 0}

class P:
    """Plain fallback — в Portal VR не используется, оставлен для тестов где show_alert требует plain."""
    CHECK = "✅"
    CROSS = "❌"
    WARNING = "⚠️"
    EXCLAMATION = "❗"
    EMPTY = "📭"
    INFO = "ℹ️"
    LOCK = "🔒"
    SCISSORS = "✂️"
    CALENDAR = "📅"
    CLOCK = "🕐"
    TIMER = "⏲"
    STAR = "⭐"
    PARTY = "🎉"
    CLAP = "👏"
    MONEY = "💰"
    RELOAD = "🔄"
    USER = "👤"
    PHONE = "📞"
    HOUSES = "🏘"
    NOTE = "📝"
    IDEA = "💡"
    BOOK = "📖"
    COMMENT = "💬"
    PLANE = "✈️"
    WRITING = "✍️"
    LIGHTNING = "⚡"
    HAND_STOP = "🤚"
    ARROW_DOWN = "⬇️"
    POINT_DOWN = "👇"
    PLUS = "➕"
    ARTIST = "👨‍🎨"
    ARTIST_WOMAN = "👩‍🎨"
    PEACH = "🍑"
    LOCATION = "📍"
    PIN = "📌"
    SEARCH = "🔎"
    EYE = "👁"
    FOLDER = "📂"
    PALETTE = "🎨"
    BARBER = "💈"
    CHART = "📊"
    PEOPLE = "👥"
    CAMERA = "📸"
    LINK = "🔗"
