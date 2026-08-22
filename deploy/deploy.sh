#!/usr/bin/env bash
set -euo pipefail
# Portal VR — быстрый старт на чистом Ubuntu 22.04/24.04 VPS
# Запуск: bash deploy/deploy.sh  (из корня проекта) или скопировать папку на VPS
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$APP_DIR"
echo "==> Portal VR deploy — $APP_DIR"

if [ ! -f .env ]; then
  echo "!! .env не найден — копирую из deploy/.env.example"
  cp deploy/.env.example .env
  echo ">> Отредактируйте .env (BOT_TOKEN, ADMIN_IDS) и запустите снова"
  exit 1
fi

echo "==> Проверка Python 3.10+"
python3 --version || { echo "Установите python3.10+"; exit 1; }

echo "==> venv"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Миграции БД (init_db создаёт таблицы + reminder_sent)"
python -c "import asyncio, storage; asyncio.run(storage.init_db()); print('DB OK')"

echo "==> Проверка премиум эмодзи"
python -c "from emoji_config import check_emoji_config; print(check_emoji_config())"

echo "==> Тесты (быстрый прогон)"
python -m pytest tests/test_portal_vr.py tests/test_reminders.py -q

echo "==> Готово. Запуск:"
echo "  source .venv/bin/activate && python bot.py  # polling"
echo "  или systemd: sudo cp deploy/portal-vr.service /etc/systemd/system/ && sudo systemctl enable --now portal-vr"
echo "  логи: journalctl -u portal-vr -f"
echo "  слоты API: curl http://localhost:8080/api/slots/today | jq"
