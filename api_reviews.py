"""
Portal VR — n8n reviews API: GET /api/reviews/latest
Возвращает свежий неопубликованный отзыв rating>=4 и помечает published.
Защита X-API-Key как в api_slots.
"""
import json
import logging
import html
import config
import storage

logger = logging.getLogger(__name__)

def _check_api_key(request) -> bool:
    expected = (getattr(config, "ADMIN_API_KEY", "") or getattr(config, "SLOTS_API_KEY", "") or "").strip()
    if not expected:
        return True
    provided = (request.headers.get("X-API-Key", "") or request.query.get("api_key", "") or "").strip()
    ok = provided == expected
    if not ok:
        logger.warning("reviews API auth failed: expected_len=%s provided_len=%s path=%s", len(expected), len(provided), request.path)
    return ok

async def get_latest_review_payload() -> dict:
    row = await storage.get_latest_unpublished_review()
    if not row:
        return {"has_review": False, "author": None, "rating": None, "text": None}
    # пометить как опубликованный, чтобы не выдать повторно
    try:
        await storage.mark_review_published(row["id"])
    except Exception as e:
        logger.warning(f"mark_review_published failed for {row['id']}: {e}")
    author = (row.get("client_name") or "").strip()
    if not author:
        # fallback на имя из booking если есть, иначе telegram_id
        try:
            booking = await storage.get_booking_with_user(row["booking_id"])
            if booking and booking.get("name"):
                author = booking["name"]
        except Exception:
            pass
    if not author:
        author = f"Гость {row['telegram_id']}"
    return {
        "has_review": True,
        "author": author,
        "rating": int(row["rating"]),
        "text": row.get("comment", "") or "",
        "booking_id": row["booking_id"],
        "created_at": row.get("created_at"),
    }

def register_reviews_routes(app):
    from aiohttp import web

    async def _unauthorized():
        return web.json_response({"error": "unauthorized", "hint": "X-API-Key header required"}, status=401)

    async def reviews_latest_handler(request):
        if not _check_api_key(request):
            return await _unauthorized()
        data = await get_latest_review_payload()
        return web.json_response(data, dumps=lambda o: json.dumps(o, ensure_ascii=False))

    app.router.add_get("/api/reviews/latest", reviews_latest_handler)
    logger.info("Portal VR reviews API route registered: /api/reviews/latest (X-API-Key protected if ADMIN_API_KEY set)")
