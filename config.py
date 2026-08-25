import os
import json as _json
from urllib.parse import urlparse
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
import logging as _logging
_cfg_logger = _logging.getLogger(__name__)


def _env_int(name: str, default: int, minimum: int | None = None) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        _cfg_logger.warning(f"config: Invalid integer for {name}: {raw}")
        return default
    if minimum is not None and value < minimum:
        _cfg_logger.warning(f"config: {name} must be >= {minimum}, got {value}")
        return default
    return value


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        _cfg_logger.warning(f"config: Invalid float for {name}: {raw}")
        return default


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class ConfigError(RuntimeError):
    pass


def is_production() -> bool:
    return APP_ENV in {"prod", "production"}


def validate_webhook_url(url: str | None = None) -> str:
    value = (WEBHOOK_URL if url is None else url).strip().rstrip("/")
    if not value:
        raise ConfigError("WEBHOOK_URL is required when BOT_MODE=webhook")
    parsed = urlparse(value)
    if parsed.scheme != "https":
        raise ConfigError("WEBHOOK_URL must start with https://")
    if not parsed.netloc or "." not in parsed.netloc:
        raise ConfigError("WEBHOOK_URL must contain a public hostname")
    if parsed.query or parsed.fragment:
        raise ConfigError("WEBHOOK_URL must not contain query string or fragment")
    return value


def validate_webhook_config() -> bool:
    validate_webhook_url(WEBHOOK_URL)
    if not WEBHOOK_PATH.strip():
        raise ConfigError("WEBHOOK_PATH must not be empty")
    if is_production() and not WEBHOOK_SECRET_TOKEN:
        raise ConfigError("SECRET_TOKEN is required in production webhook mode")
    return True


def validate_runtime_config() -> bool:
    if BOT_MODE not in {"polling", "webhook"}:
        raise ConfigError("BOT_MODE must be 'polling' or 'webhook'")
    if BOT_MODE == "webhook":
        return validate_webhook_config()
    return True


ADMIN_IDS = []
for _raw_id in os.getenv("ADMIN_IDS", "").split(","):
    _raw_id = _raw_id.strip()
    if _raw_id:
        try:
            ADMIN_IDS.append(int(_raw_id))
        except ValueError:
            _cfg_logger.warning(f"config: Invalid ADMIN_ID: {_raw_id}")


DB_PATH = os.getenv("DB_PATH", "/app/data/portal_vr.db")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Almaty")

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
BOT_MODE = os.getenv("BOT_MODE", "polling").strip().lower()
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").strip().rstrip("/")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook").strip() or "/webhook"
WEBHOOK_SECRET_TOKEN = os.getenv("SECRET_TOKEN", "").strip()
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "0.0.0.0").strip() or "0.0.0.0"
# Railway: PORT динамический, должен иметь приоритет над WEBHOOK_PORT, 8080 только дефолт для локально
WEBHOOK_PORT = _env_int("PORT", _env_int("WEBHOOK_PORT", 8080, minimum=1), minimum=1)
PORT = WEBHOOK_PORT  # алиас для явности
POLLING_CONFLICT_RETRIES = _env_int("POLLING_CONFLICT_RETRIES", 24, minimum=1)
POLLING_CONFLICT_RETRY_DELAY = _env_float("POLLING_CONFLICT_RETRY_DELAY", 5.0)
REQUIRE_REDIS_FSM = _env_bool("REQUIRE_REDIS_FSM", APP_ENV in {"prod", "production"})

VENUE_NAME = os.getenv("VENUE_NAME", os.getenv("SALON_NAME", "Portal VR"))
SALON_NAME = VENUE_NAME
MASTER_NAME = os.getenv("MASTER_NAME", "Portal VR")
MASTER_KEY = os.getenv("MASTER_KEY", "default").strip() or "default"
MASTER_DESCRIPTION = os.getenv("MASTER_DESCRIPTION", "Клуб виртуальной реальности Portal VR — полное погружение в миры будущего!")
MASTER_EXPERIENCE = os.getenv("MASTER_EXPERIENCE", "VR с 2020 года")

LOYALTY_VISIT_INTERVAL = _env_int("LOYALTY_VISIT_INTERVAL", 5, minimum=1)
LOYALTY_DISCOUNT_PERCENT = _env_int("LOYALTY_DISCOUNT_PERCENT", 10, minimum=0)
REFERRAL_BONUS = _env_int("REFERRAL_BONUS", 100, minimum=0)
VENUE_ADDRESS = os.getenv("VENUE_ADDRESS", os.getenv("SALON_ADDRESS", "г. Алматы, ул. Абая 45, ТРЦ Portal, 3 этаж"))
SALON_ADDRESS = VENUE_ADDRESS
VENUE_PHONE = os.getenv("VENUE_PHONE", os.getenv("SALON_PHONE", "+7 (771) 234-56-78"))
SALON_PHONE = VENUE_PHONE
SALON_INSTAGRAM = os.getenv("SALON_INSTAGRAM", "")
SALON_TELEGRAM = os.getenv("SALON_TELEGRAM", "")
VENUE_WORKING_HOURS = os.getenv("VENUE_WORKING_HOURS", os.getenv("SALON_WORKING_HOURS", "Ежедневно: 10:00-22:00"))
SALON_WORKING_HOURS = VENUE_WORKING_HOURS
SALON_LOCATION_LAT = float(os.getenv("SALON_LOCATION_LAT", "0.0") or "0.0")
SALON_LOCATION_LON = float(os.getenv("SALON_LOCATION_LON", "0.0") or "0.0")
PORTFOLIO_SITE_URL = os.getenv("PORTFOLIO_SITE_URL", "https://dior-nu.vercel.app/")
PORTFOLIO_SITE_TITLE = os.getenv("PORTFOLIO_SITE_TITLE", "Портфолио Dior")

def _make_activities_copy() -> dict:
    return {
        "VR Шутер": {
            "price": 5000,
            "duration": 60,
            "type": "single",
            "min_players": 1,
            "max_players": 2,
            "description": "Динамичный шутер в виртуальной реальности",
        },
        "VR Хоррор": {
            "price": 6000,
            "duration": 60,
            "type": "single",
            "min_players": 1,
            "max_players": 2,
            "description": "Ужастик — проверь нервы на прочность",
        },
        "Командная игра": {
            "price": 12000,
            "duration": 90,
            "type": "group",
            "min_players": 2,
            "max_players": 6,
            "description": "Командные миссии для друзей и коллег",
        },
        "День рождения / Корпоратив": {
            "price": 25000,
            "duration": 120,
            "type": "group",
            "min_players": 4,
            "max_players": 10,
            "description": "Праздник в VR — запомнится надолго!",
        },
    }

ACTIVITIES: dict = _make_activities_copy()

def _activities_to_services() -> dict:
    return {name: info["price"] for name, info in ACTIVITIES.items()}

def _activities_to_durations() -> dict:
    return {name: info["duration"] for name, info in ACTIVITIES.items()}

SERVICES: dict = _activities_to_services()
SERVICE_DURATIONS: dict = _activities_to_durations()

SLOT_STEP_MINUTES = 30
DEFAULT_SERVICE_DURATION_MINUTES = 60
DEFAULT_ACTIVITY_DURATION_MINUTES = 60

def get_service_duration(service_name: str) -> int:
    try:
        duration = int(SERVICE_DURATIONS.get(service_name, DEFAULT_SERVICE_DURATION_MINUTES))
    except (TypeError, ValueError):
        return DEFAULT_SERVICE_DURATION_MINUTES
    return duration if duration > 0 else DEFAULT_SERVICE_DURATION_MINUTES

def get_activity_duration(activity_name: str) -> int:
    return get_service_duration(activity_name)

def get_activity_info(activity_name: str) -> dict | None:
    return ACTIVITIES.get(activity_name)

def get_activity_price(activity_name: str) -> int:
    info = ACTIVITIES.get(activity_name)
    return int(info["price"]) if info else 0

def validate_players(activity_name: str, players: int) -> tuple[bool, str]:
    info = ACTIVITIES.get(activity_name)
    if not info:
        return False, "Активность не найдена"
    try:
        p = int(players)
    except Exception:
        return False, "Количество участников должно быть числом"
    min_p = int(info.get("min_players", 1))
    max_p = int(info.get("max_players", 10))
    if info.get("type") == "single":
        if p < min_p or p > max_p:
            return False, f"Для «{activity_name}» допустимо от {min_p} до {max_p} участников"
    else:
        if p < min_p or p > max_p:
            return False, f"Для «{activity_name}» нужно от {min_p} до {max_p} человек"
    return True, ""

def is_group_activity(activity_name: str) -> bool:
    info = ACTIVITIES.get(activity_name)
    return bool(info and info.get("type") == "group")

WORKING_HOURS = {
    "monday":    (10, 22), "tuesday":   (10, 22),
    "wednesday": (10, 22), "thursday":  (10, 22),
    "friday":    (10, 22), "saturday":  (10, 22),
    "sunday":    (10, 22),
}

TIME_SLOTS = [
    "10:00","10:30","11:00","11:30","12:00","12:30","13:00","13:30",
    "14:00","14:30","15:00","15:30","16:00","16:30","17:00","17:30",
    "18:00","18:30","19:00","19:30","20:00","20:30","21:00","21:30",
]

MAX_BOOKING_ATTEMPTS = _env_int("MAX_BOOKING_ATTEMPTS", 10, minimum=1)
MAX_ACTIVE_BOOKINGS = _env_int("MAX_ACTIVE_BOOKINGS", 3, minimum=1)
MIN_BOOKING_ADVANCE_MINUTES = _env_int("MIN_BOOKING_ADVANCE_MINUTES", 60, minimum=0)
RATE_LIMIT_WINDOW = _env_int("RATE_LIMIT_WINDOW", 1800, minimum=1)
PHONE_COUNTRY_CODE = os.getenv("PHONE_COUNTRY_CODE", "7").strip().lstrip("+") or "7"
PHONE_NATIONAL_DIGITS = _env_int("PHONE_NATIONAL_DIGITS", 10, minimum=1)
MAX_PORTFOLIO_PHOTOS = _env_int("MAX_PORTFOLIO_PHOTOS", 60, minimum=1)
MAX_PORTFOLIO_PHOTO_SIZE_BYTES = _env_int("MAX_PORTFOLIO_PHOTO_SIZE_BYTES", 10 * 1024 * 1024, minimum=1)
DAILY_DIGEST_HOUR = _env_int("DAILY_DIGEST_HOUR", 21, minimum=0)
DAILY_DIGEST_MINUTE = _env_int("DAILY_DIGEST_MINUTE", 0, minimum=0)
SCHEDULER_LOCK_TTL_SECONDS = _env_int("SCHEDULER_LOCK_TTL_SECONDS", 120, minimum=1)

SLOTS_JSON_PATH = os.getenv("SLOTS_JSON_PATH", "/tmp/portal_vr_slots.json")
SLOTS_API_ENABLED = _env_bool("SLOTS_API_ENABLED", True)
# n8n API protection — если пусто, endpoint открыт (dev); в prod задать ADMIN_API_KEY
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", os.getenv("SLOTS_API_KEY", "")).strip()
SLOTS_API_KEY = ADMIN_API_KEY  # алиас

S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "").strip()
S3_BUCKET = os.getenv("S3_BUCKET", "").strip()
S3_ACCESS_KEY_ID = os.getenv("S3_ACCESS_KEY_ID", "").strip()
S3_SECRET_ACCESS_KEY = os.getenv("S3_SECRET_ACCESS_KEY", "").strip()
S3_REGION = os.getenv("S3_REGION", "us-east-1").strip() or "us-east-1"
S3_BACKUP_PREFIX = os.getenv("S3_BACKUP_PREFIX", "backups").strip().strip("/")
PRIVACY_RETENTION_DAYS = _env_int("PRIVACY_RETENTION_DAYS", 365, minimum=1)
ADMIN_AUDIT_RETENTION_DAYS = _env_int("ADMIN_AUDIT_RETENTION_DAYS", 365, minimum=1)


async def load_config_from_db():
    global VENUE_NAME, SALON_NAME, VENUE_ADDRESS, SALON_ADDRESS, VENUE_PHONE, SALON_PHONE
    global VENUE_WORKING_HOURS, SALON_WORKING_HOURS
    global TIME_SLOTS, SERVICES, SERVICE_DURATIONS, WORKING_HOURS, ACTIVITIES
    global MASTER_NAME, MASTER_DESCRIPTION, MASTER_EXPERIENCE
    global SALON_INSTAGRAM, SALON_TELEGRAM
    global SALON_LOCATION_LAT, SALON_LOCATION_LON
    try:
        from storage import get_all_service_durations, get_all_settings, get_all_services, get_all_activities
        settings = await get_all_settings()
        if "venue_name" in settings:
            VENUE_NAME = settings["venue_name"]
            SALON_NAME = VENUE_NAME
        elif "salon_name" in settings:
            SALON_NAME = settings["salon_name"]
            VENUE_NAME = SALON_NAME
        if "address" in settings:
            VENUE_ADDRESS = settings["address"]
            SALON_ADDRESS = VENUE_ADDRESS
        if "phone" in settings:
            VENUE_PHONE = settings["phone"]
            SALON_PHONE = VENUE_PHONE
        if "hours" in settings:
            VENUE_WORKING_HOURS = settings["hours"]
            SALON_WORKING_HOURS = VENUE_WORKING_HOURS
        if "slots" in settings:
            TIME_SLOTS = [s.strip() for s in settings["slots"].split(",")]
        if "working_hours_json" in settings:
            try:
                WORKING_HOURS = _json.loads(settings["working_hours_json"])
            except Exception:
                pass
        if "master_name" in settings:
            MASTER_NAME = settings["master_name"]
        if "master_description" in settings:
            MASTER_DESCRIPTION = settings["master_description"]
        if "master_experience" in settings:
            MASTER_EXPERIENCE = settings["master_experience"]
        if "instagram" in settings:
            SALON_INSTAGRAM = settings["instagram"]
        if "telegram_contact" in settings:
            SALON_TELEGRAM = settings["telegram_contact"]
        if "location_lat" in settings:
            try:
                SALON_LOCATION_LAT = float(settings["location_lat"])
            except Exception:
                pass
        if "location_lon" in settings:
            try:
                SALON_LOCATION_LON = float(settings["location_lon"])
            except Exception:
                pass
        activities = await get_all_activities()
        if activities:
            ACTIVITIES.clear()
            ACTIVITIES.update(activities)
            SERVICES.clear()
            SERVICES.update(_activities_to_services())
            SERVICE_DURATIONS.clear()
            SERVICE_DURATIONS.update(_activities_to_durations())
        else:
            services = await get_all_services()
            if services:
                new_services = {}
                new_services.update(services)
                SERVICES.clear()
                SERVICES.update(new_services)
            durations = await get_all_service_durations()
            if durations:
                new_durations = {}
                new_durations.update(durations)
                SERVICE_DURATIONS.clear()
                SERVICE_DURATIONS.update(new_durations)
    except Exception as _e:
        _cfg_logger.error(f"Failed to load config from DB: {_e}", exc_info=True)


async def save_config_to_db():
    try:
        from storage import save_settings, save_service, save_activity
        await save_settings("venue_name", VENUE_NAME)
        await save_settings("salon_name", VENUE_NAME)
        await save_settings("address", VENUE_ADDRESS)
        await save_settings("phone", VENUE_PHONE)
        await save_settings("hours", VENUE_WORKING_HOURS)
        await save_settings("slots", ",".join(TIME_SLOTS))
        await save_settings("working_hours_json", _json.dumps(WORKING_HOURS))
        await save_settings("master_name", MASTER_NAME)
        await save_settings("master_description", MASTER_DESCRIPTION)
        await save_settings("master_experience", MASTER_EXPERIENCE)
        await save_settings("instagram", SALON_INSTAGRAM)
        await save_settings("telegram_contact", SALON_TELEGRAM)
        await save_settings("location_lat", str(SALON_LOCATION_LAT))
        await save_settings("location_lon", str(SALON_LOCATION_LON))
        for name, info in ACTIVITIES.items():
            await save_activity(
                name,
                info.get("price", 0),
                info.get("duration", DEFAULT_ACTIVITY_DURATION_MINUTES),
                info.get("type", "single"),
                info.get("min_players", 1),
                info.get("max_players", 1),
                info.get("description", ""),
            )
    except Exception as _e:
        _cfg_logger.error(f"Failed to save config to DB: {_e}", exc_info=True)
