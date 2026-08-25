# Portal VR — деплой на чистый Ubuntu VPS

Пошаговая инструкция для запуска после оплаты клиентом. Проверено на Ubuntu 22.04/24.04.

## 1. Подготовка VPS

```bash
# Обновить систему
sudo apt update && sudo apt upgrade -y

# Зависимости
sudo apt install -y python3 python3-venv python3-pip git nginx certbot python3-certbot-nginx

# Пользователь
sudo useradd -m -s /bin/bash portalvr
sudo mkdir -p /opt/portal-vr /var/lib/portal-vr
sudo chown portalvr:portalvr /opt/portal-vr /var/lib/portal-vr

# Клонировать проект (или скопировать папку)
sudo -u portalvr git clone <your-repo-url> /opt/portal-vr
# или: scp -r ./portal-vr root@IP:/opt/portal-vr
```

## 2. Конфигурация

```bash
sudo -u portalvr cp /opt/portal-vr/deploy/.env.example /opt/portal-vr/.env
sudo -u portalvr nano /opt/portal-vr/.env
# Обязательно заполнить:
# BOT_TOKEN — от @BotFather
# ADMIN_IDS — ID админа (узнать via @userinfobot)
# VENUE_NAME, VENUE_ADDRESS, VENUE_PHONE — для этого клиента
# DATABASE_URL — оставить пустым для SQLite, или postgresql://...
# TIMEZONE=Asia/Almaty
# BOT_MODE=polling (проще) или webhook (см. ниже)
```

## 3. Быстрый старт (polling, без домена) — порт из PORT

```bash
cd /opt/portal-vr
sudo -u portalvr bash deploy/deploy.sh
# скрипт: venv → pip → init_db → тесты → подскажет запуск
# Порт берётся из $PORT (Railway) → $WEBHOOK_PORT → 8080 (локально), бинд 0.0.0.0

# Ручной запуск для проверки (локально 8080, тест кастомного порта):
sudo -u portalvr bash -c 'source .venv/bin/activate && PORT=3000 python bot.py'
# лог должен показать: Slots API server started on 0.0.0.0:3000 (PORT env: 3000)
# Проверить: curl http://localhost:3000/api/slots/today | jq
# Проверить: curl http://localhost:3000/health  # {"status":"ok"}
# По умолчанию: curl http://localhost:8080/api/slots/today | jq
# Проверить: curl http://localhost:8080/health

# Автозапуск через systemd (PORT берётся из EnvironmentFile .env)
sudo cp deploy/portal-vr.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now portal-vr
sudo systemctl status portal-vr
journalctl -u portal-vr -f  # ищите "Slots API server started on 0.0.0.0:"
```

## 4. Webhook-режим (если есть домен + TLS)

1. В `.env`: `BOT_MODE=webhook`, `WEBHOOK_URL=https://portal-vr.example.com`, `SECRET_TOKEN=<random32>`, `WEBHOOK_PORT=8080` (или `PORT`, Railway перезапишет `PORT` динамически — бот читает `PORT` первым)
2. Nginx reverse proxy (приложение слушает `0.0.0.0:$PORT`, nginx проксирует на `127.0.0.1:$PORT`):

```nginx
# /etc/nginx/sites-available/portal-vr
server {
    listen 80;
    server_name portal-vr.example.com;
    location /webhook {
        proxy_pass http://127.0.0.1:8080; # или $PORT если проксируете тот же порт
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    location /api/slots/ { proxy_pass http://127.0.0.1:8080; }
    location /health { proxy_pass http://127.0.0.1:8080; }  # простой health, всегда 200
    location /ready { proxy_pass http://127.0.0.1:8080; }   # детальный health
}
```
```bash
sudo ln -s /etc/nginx/sites-available/portal-vr /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d portal-vr.example.com
# Перезапустить бота: sudo systemctl restart portal-vr
```

Бот сам ставит webhook при старте и регистрирует `/api/slots/today` + `/health` на том же порту.

## 5. n8n — автопостинг слотов (проверено)

API поднимается вместе с ботом на `WEBHOOK_HOST:WEBHOOK_PORT` (по умолчанию `0.0.0.0:8080`), отдельно стартовать не нужно. Порт задаётся в `.env` (`WEBHOOK_PORT`/`PORT`).

**Эндпоинты:**
- `GET /api/slots/today` → `{"free":[...],"busy":[...],"total":24,"date":"...","venue":"Portal VR"}` (+ алиасы `free_slots`/`busy_slots`/`total_slots`)
- `GET /api/slots?date=YYYY-MM-DD&activity=...` — фильтр по длительности
- `GET /api/slots/week` → `{"week_overview":{"2026-08-22":{"free":[...],"busy":[...],"total":24},...x7}}`
- `GET /api/slots/file` — файл `SLOTS_JSON_PATH`

**Защита:** если `ADMIN_API_KEY` задан, требуется `X-API-Key` header, иначе `401`.

**Примеры:**
```bash
curl -H "X-API-Key: $ADMIN_API_KEY" http://127.0.0.1:8080/api/slots/today
# {"free":["17:30","18:00"],"busy":["10:00"],"total":24,"free_slots":[...],"date":"2026-08-22",...}
curl -H "X-API-Key: $ADMIN_API_KEY" "http://127.0.0.1:8080/api/slots/week"
curl -H "X-API-Key: $ADMIN_API_KEY" "http://127.0.0.1:8080/api/slots?date=2026-08-23&activity=VR%20Шутер"
```

В n8n: `Schedule Trigger (08:00 Asia/Almaty)` → `HTTP Request` URL `http://portal-vr:8080/api/slots/today` + Header `X-API-Key` = `{{$env.ADMIN_API_KEY}}` → `Telegram Send Message`. Файл `SLOTS_JSON_PATH=/var/lib/portal-vr/slots.json` — альтернатива.

**Отзывы для n8n:**
- `GET /api/reviews/latest` (тот же `X-API-Key`) → `{"has_review":true,"author":"Анна","rating":5,"text":"Супер VR!","booking_id":"...","created_at":"..."}` или `{"has_review":false,...}`. При выдаче `published=1` (не выдаст повторно).
```bash
curl -H "X-API-Key: $ADMIN_API_KEY" http://127.0.0.1:8080/api/reviews/latest
curl -H "X-API-Key: $ADMIN_API_KEY" https://<app>.up.railway.app/api/reviews/latest
```
В n8n: `Schedule Trigger (10:00 daily)` → `HTTP Request` `GET /api/reviews/latest` + `X-API-Key` → `IF has_review=true` → `Telegram Send Message` в канал.

## 6. Обновление

```bash
cd /opt/portal-vr
sudo -u portalvr git pull
sudo -u portalvr bash -c 'source .venv/bin/activate && pip install -r requirements.txt'
sudo systemctl restart portal-vr
```

## 7. Бэкапы

Бэкапы SQLite — `backup.py` + cron 03:30 (см. `scheduler.py`). Для S3 заполните `S3_*` в `.env`. Ручной: `sudo -u portalvr bash -c 'source .venv/bin/activate && python -c "from backup import backup_database; print(backup_database())"'`

## 8. Проверка после деплоя

- `curl http://localhost:8080/health` → `{"status":"ok"}` (простой, всегда 200) и `curl http://localhost:8080/ready` → детальный
- Проверка порта: `PORT=3000 python bot.py` → лог `Slots API server started on 0.0.0.0:3000 (PORT env: 3000)`, `curl http://localhost:3000/health`
- В Telegram: `/start` → бронирование → за 2 часа приходит `Скоро ждём вас на ...` с премиум эмодзи и адресом (проверить `journalctl` → `2h reminder sent`).
- Админ-чат получает `Новая бронь` с игроками.
- Railway: `PORT` ставит платформа — не хардкодить 8080, лог покажет реальный порт, `0.0.0.0` обязателен.

## 9. Мультитенантность

См. раздел `Мультитенантность` в корневом `README.md` — какие файлы менять для следующего клиента.

## 10. Railway 502 — что было исправлено

- **Причина 502:** бот слушал `127.0.0.1:8080` (или игнорировал `$PORT`), Railway проксирует извне на `0.0.0.0:$PORT` → Bad Gateway. Логи `Slots API server started` показывали 8080 вместо `$PORT`.
- **Исправлено:** `config.WEBHOOK_PORT = int(os.getenv("PORT", os.getenv("WEBHOOK_PORT", 8080)))` (PORT приоритет), `WEBHOOK_HOST=0.0.0.0`, явный лог `Slots API server started on 0.0.0.0:{PORT} (PORT env: ...)`, health `/health` всегда `200` (не зависит от БД, `/ready` детальный), polling и webhook оба поднимают API (нет случая "контейнер жив, но /api/slots 502").
- **Что делать в Railway:** задать `BOT_TOKEN`, `ADMIN_IDS`, `ADMIN_API_KEY` в Variables, не задавать `WEBHOOK_PORT` (пусть берёт `PORT`), передеплоить сервис после пуша — проверить `Logs` → `Slots API server started on 0.0.0.0:XXXX` и `curl https://<app>.up.railway.app/health`.
