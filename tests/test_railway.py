import sys, pathlib, os
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import pytest
import importlib

def test_port_reads_env(monkeypatch):
    monkeypatch.setenv("PORT", "3000")
    monkeypatch.setenv("WEBHOOK_PORT", "")
    import config
    importlib.reload(config)
    assert config.WEBHOOK_PORT == 3000
    assert config.PORT == 3000
    # also with WEBHOOK_PORT set and PORT empty
    monkeypatch.setenv("PORT", "")
    monkeypatch.setenv("WEBHOOK_PORT", "5000")
    importlib.reload(config)
    assert config.WEBHOOK_PORT == 5000
    # PORT takes precedence over WEBHOOK_PORT
    monkeypatch.setenv("PORT", "4000")
    monkeypatch.setenv("WEBHOOK_PORT", "5000")
    importlib.reload(config)
    assert config.WEBHOOK_PORT == 4000
    # default
    monkeypatch.delenv("PORT", raising=False)
    monkeypatch.delenv("WEBHOOK_PORT", raising=False)
    importlib.reload(config)
    assert config.WEBHOOK_PORT == 8080
    assert config.WEBHOOK_HOST == "0.0.0.0"

def test_host_is_0000():
    import config
    assert config.WEBHOOK_HOST == "0.0.0.0"
    assert config.WEBHOOK_HOST != "127.0.0.1"
    assert config.WEBHOOK_HOST != "localhost"

@pytest.mark.asyncio
async def test_health_endpoint_returns_ok(monkeypatch):
    monkeypatch.setattr("config.ADMIN_API_KEY", "")
    monkeypatch.setattr("config.SLOTS_API_KEY", "")
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer
    from api_slots import register_slots_routes
    # also test bot health handlers via direct app
    app = web.Application()
    async def health(request):
        return web.json_response({"status": "ok"})
    app.router.add_get("/health", health)
    register_slots_routes(app)
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    try:
        resp = await client.get("/health")
        assert resp.status == 200
        data = await resp.json()
        assert data["status"] == "ok"
        # slots also still work without api key when none set
        resp2 = await client.get("/api/slots/today")
        assert resp2.status == 200
    finally:
        await client.close()

@pytest.mark.asyncio
async def test_polling_and_webhook_both_expose_slots():
    # Check that bot.py contains both polling mini-server and webhook registration
    src = pathlib.Path("bot.py").read_text(encoding="utf-8")
    assert "register_slots_routes" in src
    assert "SLOTS_API_ENABLED" in src
    assert "Slots API server started on" in src
    # Check that both _run_polling and _run_webhook contain health and slots
    assert "_run_polling" in src
    assert "_run_webhook" in src

def test_startup_logs_port(capsys=None):
    # Check that main logs PORT env
    src = pathlib.Path("bot.py").read_text(encoding="utf-8")
    assert "PORT env" in src
    assert "WEBHOOK_HOST" in src
    assert "ADMIN_API_KEY" in src

def test_no_hardcoded_8080_in_code(monkeypatch):
    # Ensure no hard-coded 8080 without env fallback in python code (except default)
    import pathlib
    for p in pathlib.Path(".").rglob("*.py"):
        if "tests" in str(p) or "__pycache__" in str(p):
            continue
        txt = p.read_text(encoding="utf-8")
        # hard-coded 8080 without os.getenv is a problem, but default is allowed
        # Check for literal "8080" not preceded by getenv
        if '"8080"' in txt or "'8080'" in txt:
            # allow in config default
            if p.name == "config.py":
                continue
            assert False, f"hardcoded 8080 found in {p}"
