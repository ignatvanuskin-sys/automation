import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import config, storage

def _future_time(minutes_ahead: int, now=None):
    tz = ZoneInfo(config.TIMEZONE)
    if now is None:
        now = datetime.now(tz)
    fut = now + timedelta(minutes=minutes_ahead)
    return fut.strftime("%Y-%m-%d"), fut.strftime("%H:%M"), fut

def _fixed(y,m,d,h,mi):
    tz = ZoneInfo(config.TIMEZONE)
    return datetime(y,m,d,h,mi, tzinfo=tz)

@pytest.mark.asyncio
async def test_migration_reminder_sent_column_exists(db):
    import aiosqlite
    async with aiosqlite.connect(config.DB_PATH) as conn:
        cur = await conn.execute("PRAGMA table_info(bookings)")
        cols = [row[1] for row in await cur.fetchall()]
        assert "reminder_sent" in cols
        assert "reminder_sent_at" in cols

@pytest.mark.asyncio
async def test_get_bookings_needing_reminder_window(db, monkeypatch):
    fixed_now = _fixed(2026,12,7,10,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed_now)
    date1, time1, _ = _future_time(120, fixed_now)
    date2, time2, _ = _future_time(30, fixed_now)
    date3, time3, _ = _future_time(180, fixed_now)
    await storage.save_booking({"date": date1, "time": time1, "name": "A", "telegram_id": 501, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
    await storage.save_booking({"date": date2, "time": time2, "name": "B", "telegram_id": 502, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
    await storage.save_booking({"date": date3, "time": time3, "name": "C", "telegram_id": 503, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
    need = await storage.get_bookings_needing_reminder(now=fixed_now)
    ids = [r["name"] for r in need]
    assert "A" in ids
    assert "B" not in ids
    assert "C" not in ids

@pytest.mark.asyncio
async def test_mark_reminder_sent_prevents_duplicate(db, monkeypatch):
    fixed_now = _fixed(2026,12,7,10,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed_now)
    date, time, _ = _future_time(120, fixed_now)
    bid = await storage.save_booking({"date": date, "time": time, "name": "D", "telegram_id": 601, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
    assert bid
    first = await storage.mark_reminder_sent(bid)
    assert first is True
    second = await storage.mark_reminder_sent(bid)
    assert second is False
    need = await storage.get_bookings_needing_reminder(now=fixed_now)
    assert all(r["id"] != bid for r in need)

@pytest.mark.asyncio
async def test_send_reminder_2h_contains_premium_and_address(db, monkeypatch):
    from scheduler import send_reminder_2h
    fixed_now = _fixed(2026,12,7,10,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed_now)
    date, time, _ = _future_time(120, fixed_now)
    bid = await storage.save_booking({"date": date, "time": time, "name": "Eva", "telegram_id": 701, "username": "", "master": config.MASTER_NAME, "service": "VR Хоррор", "price": 6000, "duration_minutes": 60, "participants": 1})
    b = (await storage.get_user_bookings(701))[0]
    bot = AsyncMock()
    await send_reminder_2h(bot, b)
    assert bot.send_message.await_count == 1
    args, kwargs = bot.send_message.call_args
    text = kwargs.get("text") or args[1]
    assert "<tg-emoji" in text
    assert "Адрес:" in text
    assert "VR Хоррор" in text
    assert b["time"] in text
    import aiosqlite
    async with aiosqlite.connect(config.DB_PATH) as conn:
        cur = await conn.execute("SELECT reminder_sent FROM bookings WHERE id=?", (bid,))
        row = await cur.fetchone()
        assert row[0] == 1

@pytest.mark.asyncio
async def test_check_and_send_2h_reminders_no_duplicate(db, monkeypatch):
    from scheduler import check_and_send_2h_reminders
    fixed_now = _fixed(2026,12,7,9,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed_now)
    with patch.object(storage, "get_now", return_value=fixed_now):
        date, time, _ = _future_time(120, fixed_now)
        await storage.save_booking({"date": date, "time": time, "name": "F", "telegram_id": 801, "username": "", "master": config.MASTER_NAME, "service": "Командная игра", "price": 12000, "duration_minutes": 90, "participants": 4})
        bot = AsyncMock()
        await check_and_send_2h_reminders(bot)
        assert bot.send_message.await_count == 1
        bot.reset_mock()
        await check_and_send_2h_reminders(bot)
        assert bot.send_message.await_count == 0

@pytest.mark.asyncio
async def test_check_and_send_logs(db, monkeypatch, caplog):
    from scheduler import check_and_send_2h_reminders
    import logging
    caplog.set_level(logging.INFO)
    fixed_now = _fixed(2026,12,7,9,0)
    monkeypatch.setattr(storage, "get_now", lambda tz=None: fixed_now)
    with patch.object(storage, "get_now", return_value=fixed_now):
        date, time, _ = _future_time(120, fixed_now)
        await storage.save_booking({"date": date, "time": time, "name": "G", "telegram_id": 901, "username": "", "master": config.MASTER_NAME, "service": "VR Шутер", "price": 5000, "duration_minutes": 60, "participants": 1})
        bot = AsyncMock()
        await check_and_send_2h_reminders(bot)
        assert any("reminder" in rec.message.lower() or "2h" in rec.message.lower() for rec in caplog.records)
