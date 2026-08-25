import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pytest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import patch, AsyncMock
import config, storage

def _fixed(y,m,d,h,mi):
    return datetime(y,m,d,h,mi, tzinfo=ZoneInfo(config.TIMEZONE))

@pytest.mark.asyncio
async def test_120min_blocks_four_slots(db, monkeypatch):
    tz = ZoneInfo(config.TIMEZONE)
    fixed = _fixed(2026,8,25,8,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed)
    monkeypatch.setattr("handlers.booking.get_now", lambda tz: fixed)
    import aiosqlite
    bid = await storage.save_booking({"date": "2026-08-25", "time": "14:00", "name": "A", "telegram_id": 1, "username": "", "master": config.MASTER_NAME, "service": "День рождения / Корпоратив", "price": 25000, "duration_minutes": 120, "participants": 5})
    assert bid is not None
    async with aiosqlite.connect(config.DB_PATH) as conn:
        cur = await conn.execute("SELECT slot_time FROM booking_slots WHERE booking_id=? ORDER BY slot_time", (bid,))
        rows = [r[0] for r in await cur.fetchall()]
    assert rows == ["14:00", "14:30", "15:00", "15:30"]

@pytest.mark.asyncio
async def test_15_00_rejected_after_14_00_120_blocked(db, monkeypatch):
    fixed = _fixed(2026,8,25,8,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed)
    await storage.save_booking({"date": "2026-08-25", "time": "14:00", "name": "A", "telegram_id": 1, "username": "", "master": config.MASTER_NAME, "service": "День рождения / Корпоратив", "price": 25000, "duration_minutes": 120, "participants": 5})
    bid2 = await storage.save_booking({"date": "2026-08-25", "time": "15:00", "name": "B", "telegram_id": 2, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
    assert bid2 is None

@pytest.mark.asyncio
async def test_14_00_120_rejected_if_15_00_taken(db, monkeypatch):
    fixed = _fixed(2026,8,25,8,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed)
    bid1 = await storage.save_booking({"date": "2026-08-25", "time": "15:00", "name": "C", "telegram_id": 3, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
    assert bid1 is not None
    # try 14:00 120 — needs 14:00,14:30,15:00,15:30 → 15:00 busy
    bid2 = await storage.save_booking({"date": "2026-08-25", "time": "14:00", "name": "D", "telegram_id": 4, "username": "", "master": config.MASTER_NAME, "service": "День рождения / Корпоратив", "price": 25000, "duration_minutes": 120, "participants": 5})
    assert bid2 is None
    # also via availability check
    from handlers.booking import _get_available_slots
    with patch("handlers.booking.get_now", return_value=fixed):
        with patch.object(storage, "get_now", return_value=fixed):
            slots = await _get_available_slots("2026-08-25", config.MASTER_NAME, duration_minutes=120)
            assert slots.get("14:00") == "busy"

@pytest.mark.asyncio
async def test_api_reflects_blocked_intervals(db, monkeypatch):
    fixed = _fixed(2026,8,25,8,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed)
    await storage.save_booking({"date": "2026-08-25", "time": "14:00", "name": "E", "telegram_id": 5, "username": "", "master": config.MASTER_NAME, "service": "День рождения / Корпоратив", "price": 25000, "duration_minutes": 120, "participants": 5})
    data = await storage.get_free_slots_data("2026-08-25", None)
    assert "14:00" in data["busy_slots"]
    assert "14:30" in data["busy_slots"]
    assert "15:00" in data["busy_slots"]
    assert "15:30" in data["busy_slots"]
    data2 = await storage.get_free_slots_data("2026-08-25", "День рождения / Корпоратив")
    assert "14:00" not in data2["free_slots"]
    assert "14:00" in data2["busy_slots"]
    # api week
    from api_slots import get_week_payload
    monkeypatch.setattr("api_slots.get_now", lambda tz=None: fixed)
    # also need storage.get_now already patched
    week = await get_week_payload("День рождения / Корпоратив")
    assert "2026-08-25" in week["week_overview"]
    assert "14:00" in week["week_overview"]["2026-08-25"]["busy"]
