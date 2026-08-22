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

## 3. Быстрый старт (polling, без домена)

```bash
cd /opt/portal-vr
sudo -u portalvr bash deploy/deploy.sh
# скрипт: venv → pip → init_db → тесты → подскажет запуск

# Ручной запуск для проверки
sudo -u portalvr bash -c 'source .venv/bin/activate && python bot.py'
# Проверить: curl http://localhost:8080/api/slots/today | jq
# Проверить: curl http://localhost:8080/health

# Автозапуск через systemd
sudo cp deploy/portal-vr.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now portal-vr
sudo systemctl status portal-vr
journalctl -u portal-vr -f
```

## 4. Webhook-режим (если есть домен + TLS)

1. В `.env`: `BOT_MODE=webhook`, `WEBHOOK_URL=https://portal-vr.example.com`, `SECRET_TOKEN=<random32>`, `WEBHOOK_PORT=8080`
2. Nginx reverse proxy:

```nginx
# /etc/nginx/sites-available/portal-vr
server {
    listen 80;
    server_name portal-vr.example.com;
    location /webhook {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    location /api/slots/ { proxy_pass http://127.0.0.1:8080; }
    location /health { proxy_pass http://127.0.0.1:8080; }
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

- `curl http://localhost:8080/health` → `{"status":"ok"}`
- В Telegram: `/start` → бронирование → за 2 часа приходит `Скоро ждём вас на ...` с премиум эмодзи и адресом (проверить `journalctl` → `2h reminder sent`).
- Админ-чат получает `Новая бронь` с игроками.

## 9. Мультитенантность

См. раздел `Мультитенантность` в корневом `README.md` — какие файлы менять для следующего клиента.
