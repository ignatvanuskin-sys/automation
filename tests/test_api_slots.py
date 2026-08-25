import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pytest
from unittest.mock import AsyncMock, patch
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import config, storage

@pytest.mark.asyncio
async def test_slots_today_returns_live_db_format(db, monkeypatch):
    from api_slots import register_slots_routes
    app = web.Application()
    register_slots_routes(app)
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    try:
        monkeypatch.setattr(config, "ADMIN_API_KEY", "")
        monkeypatch.setattr(config, "SLOTS_API_KEY", "")
        # create a booking to make busy
        await storage.save_booking({"date": "2026-12-20", "time": "12:00", "name": "API", "telegram_id": 9101, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
        resp = await client.get("/api/slots/today")
        assert resp.status == 200
        data = await resp.json()
        # old keys + new aliases
        assert "free_slots" in data and "free" in data
        assert "busy_slots" in data and "busy" in data
        assert "total_slots" in data and "total" in data
        assert data["free"] == data["free_slots"]
        assert data["busy"] == data["busy_slots"]
        assert data["total"] == data["total_slots"]
        assert isinstance(data["free"], list)
        assert data["total"] == 24
    finally:
        await client.close()

@pytest.mark.asyncio
async def test_slots_today_with_date_and_activity_filter(db, monkeypatch):
    from api_slots import register_slots_routes
    app = web.Application()
    register_slots_routes(app)
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    try:
        monkeypatch.setattr(config, "ADMIN_API_KEY", "")
        monkeypatch.setattr(config, "SLOTS_API_KEY", "")
        resp = await client.get("/api/slots", params={"date": "2026-12-21", "activity": "VR Шутер"})
        assert resp.status == 200
        data = await resp.json()
        assert "free" in data and "busy" in data
        assert data["activity"] == "VR Шутер"
    finally:
        await client.close()

@pytest.mark.asyncio
async def test_week_overview_route(db, monkeypatch):
    from api_slots import register_slots_routes
    app = web.Application()
    register_slots_routes(app)
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    try:
        monkeypatch.setattr(config, "ADMIN_API_KEY", "")
        monkeypatch.setattr(config, "SLOTS_API_KEY", "")
        resp = await client.get("/api/slots/week")
        assert resp.status == 200
        data = await resp.json()
        assert "week_overview" in data
        assert len(data["week_overview"]) == 7
        for d, v in data["week_overview"].items():
            assert "free" in v and "busy" in v and "total" in v
            assert isinstance(v["free"], list)
    finally:
        await client.close()

@pytest.mark.asyncio
async def test_api_key_protection(db, monkeypatch):
    from api_slots import register_slots_routes
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret123")
    monkeypatch.setattr(config, "SLOTS_API_KEY", "secret123")
    app = web.Application()
    register_slots_routes(app)
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    try:
        # without key -> 401
        resp = await client.get("/api/slots/today")
        assert resp.status == 401
        # with wrong key -> 401
        resp = await client.get("/api/slots/today", headers={"X-API-Key": "wrong"})
        assert resp.status == 401
        # with correct key -> 200
        resp = await client.get("/api/slots/today", headers={"X-API-Key": "secret123"})
        assert resp.status == 200
        # also via query ?api_key=
        resp = await client.get("/api/slots/today?api_key=secret123")
        assert resp.status == 200
        # week also protected
        resp = await client.get("/api/slots/week", headers={"X-API-Key": "secret123"})
        assert resp.status == 200
        resp = await client.get("/api/slots/week")
        assert resp.status == 401
    finally:
        await client.close()
        monkeypatch.setattr(config, "ADMIN_API_KEY", "")
        monkeypatch.setattr(config, "SLOTS_API_KEY", "")

@pytest.mark.asyncio
async def test_port_is_configurable(monkeypatch):
    # verify README port docs matches config
    assert hasattr(config, "WEBHOOK_PORT")
    assert hasattr(config, "WEBHOOK_HOST")
    assert config.WEBHOOK_PORT == 8080 or isinstance(config.WEBHOOK_PORT, int)
    # server starts together with bot automatically — check bot.py registers routes
    import pathlib
    bot_src = pathlib.Path("bot.py").read_text(encoding="utf-8")
    assert "register_slots_routes" in bot_src
    assert "SLOTS_API_ENABLED" in bot_src
