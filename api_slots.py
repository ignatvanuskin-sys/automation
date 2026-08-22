"""
Portal VR — n8n integration: единый источник правды по слотам.
- JSON-эндпоинт: GET /api/slots/today  и  GET /api/slots?date=YYYY-MM-DD&activity=...
- Week: GET /api/slots/week (7 дней)
- Файл: SLOTS_JSON_PATH — обновляется при каждой брони/отмене
Защита: X-API-Key (ADMIN_API_KEY) если задан в .env, иначе открыто (dev).
"""
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import config
import storage
from tz_utils import get_now

logger = logging.getLogger(__name__)

def _with_aliases(data: dict) -> dict:
    """Добавить короткие ключи free/busy/total для совместимости с ТЗ."""
    data["free"] = data.get("free_slots", [])
    data["busy"] = data.get("busy_slots", [])
    data["total"] = data.get("total_slots", 0)
    return data

async def get_slots_payload(date_str: str | None = None, activity: str | None = None) -> dict:
    if not date_str:
        date_str = get_now(config.TIMEZONE).strftime("%Y-%m-%d")
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        date_str = get_now(config.TIMEZONE).strftime("%Y-%m-%d")
    if activity and activity not in config.ACTIVITIES:
        activity = None
    data = await storage.get_free_slots_data(date_str, activity)
    data = _with_aliases(data)
    try:
        await storage.write_slots_json(date_str, activity)
    except Exception as e:
        logger.warning(f"write_slots_json in API failed: {e}")
    return data

async def get_week_payload(activity: str | None = None) -> dict:
    if activity and activity not in config.ACTIVITIES:
        activity = None
    base = get_now(config.TIMEZONE).date()
    days = {}
    for i in range(7):
        d = (base + timedelta(days=i)).strftime("%Y-%m-%d")
        data = await storage.get_free_slots_data(d, activity)
        data = _with_aliases(data)
        days[d] = {"free": data["free"], "busy": data["busy"], "total": data["total"], "free_slots": data["free_slots"], "busy_slots": data["busy_slots"]}
    return {
        "venue": getattr(config, "VENUE_NAME", getattr(config, "SALON_NAME", "Portal VR")),
        "activity": activity,
        "week_overview": days,
        "generated_at": get_now(config.TIMEZONE).isoformat(),
    }

def _check_api_key(request) -> bool:
    expected = (getattr(config, "ADMIN_API_KEY", "") or getattr(config, "SLOTS_API_KEY", "") or "").strip()
    if not expected:
        return True
    provided = (request.headers.get("X-API-Key", "") or request.query.get("api_key", "") or "").strip()
    ok = provided == expected
    if not ok:
        # Debug без утечки секрета — только длины и факт совпадения
        logger.warning(
            "slots API auth failed: expected_len=%s provided_len=%s match=%s path=%s",
            len(expected), len(provided), ok, request.path,
        )
    return ok

def register_slots_routes(app):
    from aiohttp import web

    async def _unauthorized():
        return web.json_response({"error": "unauthorized", "hint": "X-API-Key header required"}, status=401)

    async def slots_today_handler(request):
        if not _check_api_key(request):
            return await _unauthorized()
        activity = request.query.get("activity")
        date_str = get_now(config.TIMEZONE).strftime("%Y-%m-%d")
        data = await get_slots_payload(date_str, activity)
        return web.json_response(data, dumps=lambda o: json.dumps(o, ensure_ascii=False))

    async def slots_handler(request):
        if not _check_api_key(request):
            return await _unauthorized()
        date_str = request.query.get("date")
        activity = request.query.get("activity")
        data = await get_slots_payload(date_str, activity)
        return web.json_response(data, dumps=lambda o: json.dumps(o, ensure_ascii=False))

    async def slots_week_handler(request):
        if not _check_api_key(request):
            return await _unauthorized()
        activity = request.query.get("activity")
        data = await get_week_payload(activity)
        return web.json_response(data, dumps=lambda o: json.dumps(o, ensure_ascii=False))

    async def slots_file_handler(request):
        if not _check_api_key(request):
            return await _unauthorized()
        path = Path(getattr(config, "SLOTS_JSON_PATH", "/tmp/portal_vr_slots.json"))
        if path.exists():
            try:
                text = path.read_text(encoding="utf-8")
                # добавить алиасы если файл старый
                try:
                    obj = json.loads(text)
                    if "free" not in obj and "free_slots" in obj:
                        obj = _with_aliases(obj)
                        text = json.dumps(obj, ensure_ascii=False, indent=2)
                except Exception:
                    pass
                return web.Response(text=text, content_type="application/json; charset=utf-8")
            except Exception as e:
                return web.json_response({"error": str(e)}, status=500)
        data = await get_slots_payload()
        return web.json_response(data, dumps=lambda o: json.dumps(o, ensure_ascii=False))

    app.router.add_get("/api/slots/today", slots_today_handler)
    app.router.add_get("/api/slots", slots_handler)
    app.router.add_get("/api/slots/week", slots_week_handler)
    app.router.add_get("/api/slots/file", slots_file_handler)
    app.router.add_get("/slots.json", slots_file_handler)

    logger.info("Portal VR slots API routes registered: /api/slots/today, /api/slots, /api/slots/week, /slots.json (X-API-Key protected if ADMIN_API_KEY set)")
