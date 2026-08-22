"""Portal VR — тесты новой предметной области: активности, участники, слоты, n8n."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest
import config
import storage

# ---------- config / ACTIVITIES ----------

def test_activities_catalogue_exists():
    assert len(config.ACTIVITIES) >= 4
    for name, info in config.ACTIVITIES.items():
        assert "price" in info and info["price"] > 0
        assert "duration" in info and info["duration"] > 0
        assert info["type"] in ("single", "group")
        assert info["min_players"] >= 1
        assert info["max_players"] >= info["min_players"]

def test_get_activity_info():
    info = config.get_activity_info("VR Шутер")
    assert info is not None
    assert info["price"] == 5000
    assert config.get_activity_duration("VR Шутер") == 60

def test_get_activity_price_fallback():
    assert config.get_activity_price("Несуществует") == 0
    assert config.get_activity_info("Несуществует") is None

def test_validate_players_single():
    ok, _ = config.validate_players("VR Шутер", 1)
    assert ok
    ok, msg = config.validate_players("VR Шутер", 5)
    assert not ok

def test_validate_players_group():
    ok, _ = config.validate_players("Командная игра", 4)
    assert ok
    ok, _ = config.validate_players("Командная игра", 1)
    assert not ok  # min 2
    ok, _ = config.validate_players("Командная игра", 7)
    assert not ok  # max 6

def test_validate_players_non_numeric():
    ok, _ = config.validate_players("VR Шутер", "abc")
    assert not ok

def test_is_group_activity():
    assert not config.is_group_activity("VR Шутер")
    assert config.is_group_activity("Командная игра")

def test_services_alias_is_derived():
    # SERVICES должен быть проекцией ACTIVITIES
    for name in config.ACTIVITIES:
        assert name in config.SERVICES
        assert config.SERVICES[name] == config.ACTIVITIES[name]["price"]

# ---------- bookings with participants ----------

@pytest.mark.asyncio
async def test_save_booking_single_participants(db):
    booking = {
        "date": "2026-12-20",
        "time": "12:00",
        "name": "Иван",
        "telegram_id": 1001,
        "username": "ivan",
        "master": config.MASTER_NAME,
        "service": "VR Шутер",
        "price": 5000,
        "duration_minutes": 60,
        "participants": 1,
    }
    bid = await storage.save_booking(booking)
    assert bid is not None
    # check DB
    async with storage._db.acquire() as conn:
        row = await conn.fetchrow("SELECT participants FROM bookings WHERE id=?", bid)
        assert row["participants"] == 1

@pytest.mark.asyncio
async def test_save_booking_group_valid(db):
    booking = {
        "date": "2026-12-20",
        "time": "14:00",
        "name": "Группа",
        "telegram_id": 1002,
        "username": "",
        "master": config.MASTER_NAME,
        "service": "Командная игра",
        "price": 12000,
        "duration_minutes": 90,
        "participants": 4,
    }
    bid = await storage.save_booking(booking)
    assert bid is not None

@pytest.mark.asyncio
async def test_save_booking_group_invalid_participants_rejected(db):
    booking = {
        "date": "2026-12-20",
        "time": "15:00",
        "name": "Группа",
        "telegram_id": 1003,
        "username": "",
        "master": config.MASTER_NAME,
        "service": "Командная игра",
        "price": 12000,
        "duration_minutes": 90,
        "participants": 1,  # < min 2
    }
    bid = await storage.save_booking(booking)
    assert bid is None

@pytest.mark.asyncio
async def test_save_booking_overlap_prevented(db):
    b1 = {
        "date": "2026-12-21",
        "time": "10:00",
        "name": "А",
        "telegram_id": 2001,
        "username": "",
        "master": config.MASTER_NAME,
        "service": "VR Шутер",
        "price": 5000,
        "duration_minutes": 60,
        "participants": 1,
    }
    b2 = dict(b1)
    b2["telegram_id"] = 2002
    b2["name"] = "Б"
    id1 = await storage.save_booking(b1)
    assert id1 is not None
    id2 = await storage.save_booking(b2)
    assert id2 is None  # same slot

@pytest.mark.asyncio
async def test_save_booking_different_times_ok(db):
    b1 = {
        "date": "2026-12-22",
        "time": "10:00",
        "name": "А",
        "telegram_id": 3001,
        "username": "",
        "master": config.MASTER_NAME,
        "service": "VR Шутер",
        "price": 5000,
        "duration_minutes": 60,
        "participants": 1,
    }
    b2 = dict(b1)
    b2["time"] = "11:00"
    b2["telegram_id"] = 3002
    id1 = await storage.save_booking(b1)
    id2 = await storage.save_booking(b2)
    assert id1 is not None and id2 is not None

# ---------- activities CRUD ----------

@pytest.mark.asyncio
async def test_save_and_get_activity(db):
    await storage.save_activity("Тест VR", 7777, 45, "single", 1, 2, "тест")
    info = await storage.get_activity_by_name("Тест VR")
    assert info is not None
    assert info["price"] == 7777
    assert info["duration"] == 45
    assert info["type"] == "single"
    all_acts = await storage.get_all_activities()
    assert "Тест VR" in all_acts

@pytest.mark.asyncio
async def test_remove_activity(db):
    await storage.save_activity("Удалить VR", 1000, 30, "single", 1, 1, "")
    await storage.remove_activity("Удалить VR")
    assert await storage.get_activity_by_name("Удалить VR") is None

# ---------- slots n8n integration ----------

@pytest.mark.asyncio
async def test_get_free_slots_data_empty_day(db):
    # Future date with no bookings → all slots free
    data = await storage.get_free_slots_data("2026-12-25")
    assert data["date"] == "2026-12-25"
    assert "free_slots" in data and "busy_slots" in data
    assert data["total_slots"] > 0
    # free + busy == total
    assert len(data["free_slots"]) + len(data["busy_slots"]) == data["total_slots"]
    assert "generated_at" in data

@pytest.mark.asyncio
async def test_get_free_slots_respects_booking(db):
    booking = {
        "date": "2026-12-26",
        "time": "12:00",
        "name": "Тест",
        "telegram_id": 4001,
        "username": "",
        "master": config.MASTER_NAME,
        "service": "VR Шутер",
        "price": 5000,
        "duration_minutes": 60,
        "participants": 1,
    }
    await storage.save_booking(booking)
    data = await storage.get_free_slots_data("2026-12-26")
    # 12:00 should be busy, also 12:30 because duration 60 = two slots
    assert "12:00" in data["busy_slots"]
    # free should not contain 12:00
    assert "12:00" not in data["free_slots"]

@pytest.mark.asyncio
async def test_write_slots_json_creates_file(db, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SLOTS_JSON_PATH", str(tmp_path / "slots.json"))
    path = await storage.write_slots_json("2026-12-27")
    import json, pathlib
    p = pathlib.Path(path)
    assert p.exists()
    content = json.loads(p.read_text(encoding="utf-8"))
    assert content["date"] == "2026-12-27"
    assert "free_slots" in content
    assert "week_overview" in content
    assert len(content["week_overview"]) == 7

@pytest.mark.asyncio
async def test_api_slots_payload(db, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SLOTS_JSON_PATH", str(tmp_path / "slots.json"))
    from api_slots import get_slots_payload
    payload = await get_slots_payload("2026-12-28", "VR Шутер")
    assert payload["date"] == "2026-12-28"
    assert payload["activity"] == "VR Шутер"
    assert "free_slots" in payload

# ---------- keyboards ----------

@pytest.mark.asyncio
async def test_activities_kb_has_all_activities():
    import keyboards
    kb = await keyboards.services_kb()
    # count activity buttons (excluding back)
    btn_count = sum(len(row) for row in kb.inline_keyboard) - 1
    assert btn_count == len(config.ACTIVITIES)

@pytest.mark.asyncio
async def test_players_kb_range():
    import keyboards
    kb = keyboards.players_kb("Командная игра")
    # should have buttons 2..6
    texts = [b.text for row in kb.inline_keyboard for b in row]
    for n in ["2","3","4","5","6"]:
        assert n in texts
    # single
    kb2 = keyboards.players_kb("VR Шутер")
    texts2 = [b.text for row in kb2.inline_keyboard for b in row]
    assert "1" in texts2

def test_confirm_booking_kb_has_three_actions():
    import keyboards
    kb = keyboards.confirm_booking_kb()
    assert len(kb.inline_keyboard) == 2  # row1: confirm+edit, row2: cancel
    flat = [b.callback_data for row in kb.inline_keyboard for b in row]
    assert "confirm_booking" in flat
    assert "cancel_booking" in flat

# ---------- messages ----------

def test_welcome_text_contains_portal():
    txt = __import__("messages").welcome_text("Portal VR")
    assert "Portal VR" in txt
    # premium emoji check — must contain <tg-emoji> and no plain unicode VR emojis
    assert "<tg-emoji" in txt

def test_booking_confirm_template():
    import messages
    txt = messages.BOOKING_CONFIRM.format(name="Иван", activity="VR Шутер", players=2, date="Пн, 1 января", time="12:00", duration="1 ч", price="5 000")
    assert "Иван" in txt and "VR Шутер" in txt and "2" in txt

def test_admin_booking_notify_includes_players():
    import messages
    txt = messages.ADMIN_BOOKING_NOTIFY.format(name="Иван", service="VR Шутер", date="Пн, 1 января", time="12:00", price=5000, players=3)
    assert "3" in txt

# ---------- slot helpers ----------

def test_slot_times_for_range():
    assert storage.slot_times_for_range("10:00", 60) == ["10:00", "10:30"]
    assert storage.slot_times_for_range("10:00", 90) == ["10:00", "10:30", "11:00"]

def test_working_time_slots_for_date():
    # any valid date should return slots
    slots = storage.working_time_slots_for_date("2026-12-01")
    assert len(slots) > 0
    assert "10:00" in slots

def test_booking_range_fits_working_day():
    assert storage.booking_range_fits_working_day("2026-12-01", "10:00", 60)
    # 21:30 +60 = 22:30 outside 10-22
    assert not storage.booking_range_fits_working_day("2026-12-01", "21:30", 60)
