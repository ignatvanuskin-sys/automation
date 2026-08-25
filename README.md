# Portal VR — Telegram-бот бронирования

Адаптация архитектуры `nailshop_deploy` под бронирование VR-активностей заведения **Portal VR**.

## Стек
- aiogram 3.x, SQLAlchemy (async via `db.py` + aiosqlite / asyncpg), SQLite (dev) / PostgreSQL (prod)
- FSM (FileStorage / Redis), APScheduler, aiohttp

## Структура (как в nailshop_deploy)
```
bot.py          — инициализация, webhook/polling, регистрация роутов + slots API
config.py       — VENUE_NAME, ACTIVITIES (цена, длительность, тип, мин/макс игроков), часы, слоты
db.py           — async pool (PG/SQLite)
storage.py      — bookings с participants, activities table, слоты, n8n JSON
keyboards.py    — активности, даты (7 дней), время, игроки, подтверждение
messages.py     — VR тексты 🎮 👾 🕶️ ⚡️
handlers/booking.py — FSM: активность → игроки (если group) → дата → время → имя → подтверждение → save → notify
handlers/start.py, info.py — приветствие Portal VR, цены, контакты
handlers/admin.py — CRUD активностей, настройки, экспорт, блокировки
api_slots.py    — n8n единый источник правды по слотам
tests/          — pytest, 368 passed
```

## Активности (конфигурируемые, не хардкод)
`config.ACTIVITIES` (и таблица `activities` в БД):

- **VR Шутер** — 5000₸, 60 мин, single, 1-2 чел
- **VR Хоррор** — 6000₸, 60 мин, single, 1-2 чел
- **Командная игра** — 12000₸, 90 мин, group, 2-6 чел
- **День рождения / Корпоратив** — 25000₸, 120 мин, group, 4-10 чел

Цены, длительность, тип, лимиты, адрес, часы — в `config.py` / `.env` и таблице `settings`/`activities` (через админку или `save_config_to_db()`).

## Сценарий FSM
```
/start → приветствие Portal VR
→ Выбор активности (inline, с ценой)
→ Если group — запрос количества игроков (валидация min/max, кнопки + ручной ввод)
→ Выбор даты — ближайшие 7 дней
→ Выбор времени — только свободные слоты (проверка занятости, локи, unavailable)
→ Экран подтверждения: сводка (активность, дата, время, игроков, длительность, цена) + Подтвердить / Изменить / Отмена
→ Сохранение в БД, уведомление владельцу (служебный чат ADMIN_IDS), клиенту подтверждение с адресом
→ write_slots_json() — обновляет файл для n8n
```

Логика занятости переиспользована из nailshop: `booking_slots` + `slot_locks` + `unavailable_periods`, проверка `time_ranges_overlap`, транзакции.

## n8n интеграция — единый источник правды (проверено на живом боте)
API стартует **вместе с ботом** (polling и webhook) на `0.0.0.0:${PORT}` — порт берётся из переменной окружения `PORT` (Railway) с фолбэком `WEBHOOK_PORT`/`8080` для локально, `WEBHOOK_HOST` по умолчанию `0.0.0.0` (не `127.0.0.1`), отдельной команды не нужно. Лог при старте: `Slots API server started on 0.0.0.0:3000 (PORT env: 3000)` / `Webhook server listening on 0.0.0.0:8080`.

**Эндпоинты (живая БД, формат ТЗ):**
- `GET /health` → `{"status":"ok"}` — простой health для Railway, всегда 200 если процесс жив.
- `GET /ready` → детальный `get_health_status()` (БД, scheduler) — для диагностики.
- `GET /api/slots/today` → `{ "free": ["17:30",...], "busy": [...], "total": 24, "free_slots": [...], "busy_slots": [...], "total_slots":24, "date":"2026-08-22", "venue":"Portal VR", "generated_at":"..." }` — алиасы `free/busy/total` + длинные ключи.
- `GET /api/slots?date=YYYY-MM-DD&activity=VR%20Шутер` — слоты на дату с учётом длительности.
- `GET /api/slots/week` → `{ "venue":"Portal VR", "week_overview": {"2026-08-22":{"free":[...],"busy":[...],"total":24}, ...x7}, "generated_at":"..." }`
- `GET /api/slots/file` и `GET /slots.json` — содержимое `SLOTS_JSON_PATH`.

**Защита:** если `ADMIN_API_KEY` задан, все `/api/slots/*` требуют `X-API-Key: <key>` (или `?api_key=`), иначе `401`. Без ключа — открыто (dev). Health (`/health`, `/ready`) без защиты.

**Примеры (локально `PORT=3000` и Railway):**
```bash
# локально с кастомным портом — проверить что биндится именно туда
PORT=3000 python bot.py
# лог: Slots API server started on 0.0.0.0:3000 (PORT env: 3000)
curl http://localhost:3000/health  # {"status":"ok"}
curl -H "X-API-Key: $ADMIN_API_KEY" http://localhost:3000/api/slots/today
# -> {"free":["17:30","18:00"],"busy":["10:00",...],"total":24,...}
# Railway — PORT ставит платформа, 8080 только дефолт:
curl -H "X-API-Key: $ADMIN_API_KEY" https://<app>.up.railway.app/api/slots/today
curl -H "X-API-Key: $ADMIN_API_KEY" "https://<app>.up.railway.app/api/slots/week"
```
В n8n: `HTTP Request` → URL `http://portal-vr:8080/api/slots/today` (локально) или `https://<app>.up.railway.app/api/slots/today` (prod) + Header `X-API-Key` = `{{$env.ADMIN_API_KEY}}`.

**Отзывы для n8n:**
- `GET /api/reviews/latest` (тот же `X-API-Key`) → `{"has_review":true,"author":"Анна","rating":5,"text":"Супер VR!","booking_id":"...","created_at":"..."}` или `{"has_review":false,...}` если нет. При выдаче `published=1` (не выдаст повторно).
```bash
curl -H "X-API-Key: $ADMIN_API_KEY" http://localhost:8080/api/reviews/latest
# {"has_review":true,"author":"B","rating":5,"text":"Отлично, супер VR!"}
curl -H "X-API-Key: $ADMIN_API_KEY" https://<app>.up.railway.app/api/reviews/latest
```

## Быстрый старт
```bash
cp .env.example .env  # вставь BOT_TOKEN от @BotFather, ADMIN_IDS
pip install -r requirements.txt
python bot.py  # polling по умолчанию
# или webhook:
BOT_MODE=webhook WEBHOOK_URL=https://example.com python bot.py
```

## Тесты
```bash
python -m pytest -v
# 374 passed, 3 skipped (PG integration, требуют POSTGRES_TEST_DATABASE_URL)
python -m pytest tests/test_portal_vr.py tests/test_reminders.py -v  # 28 VR + 6 reminders
```

## Админка
`/admin` → Брони, Активности (добавить/редактировать формат `Название, цена, длительность, тип, мин, макс`), Галерея, Соцсети, Настройки (адрес/телефон/часы), Экспорт CSV, Статистика, Аудит, Блокировки.

## Напоминания за 2 часа (замыкает воронку)
- Фоновая задача `scheduler.check_and_send_2h_reminders` каждые 5 мин (через `APScheduler` + `storage.get_bookings_needing_reminder`), флаг `bookings.reminder_sent`/`reminder_sent_at` предотвращает дубль при рестарте.
- Текст: `Скоро ждём вас на [активность] в [время]! Адрес: [адрес]` с премиум `<tg-emoji>` (`E.BELL`, `E.VR`, `E.PIN`), логи `logger.info("2h reminder sent...")`.
- Тесты: `tests/test_reminders.py` (6 тестов, реальный прогон).

## Деплой
См. `deploy/README.md` + `deploy/deploy.sh` + `deploy/portal-vr.service`. Быстрый старт на Ubuntu: `bash deploy/deploy.sh`. Health: `curl /health`, слоты: `curl /api/slots/today`.

## Мультитенантность — что менять для нового клиента
Жёстко привязано к Portal VR (проверить перед продажей следующему бизнесу):
- `config.py` / `.env`: `VENUE_NAME`/`SALON_NAME`, `VENUE_ADDRESS`/`SALON_ADDRESS`, `VENUE_PHONE`/`SALON_PHONE`, `VENUE_WORKING_HOURS`, `WORKING_HOURS` (словарь), `TIME_SLOTS`, `ACTIVITIES` (4 активности с ценой/длительностью/type/min_max/description), `MASTER_NAME`/`MASTER_DESCRIPTION`
- `storage.py`: таблица `activities` (миграция `_ensure_activities_table`), `bookings.participants`/`reminder_sent` — схема общая, но дефолтные данные из `config.ACTIVITIES` подставятся через `save_config_to_db()`
- `messages.py`: `welcome_text`, `about_venue_text`, `CONTACTS`, `BOOKING_CONFIRMED` (адрес), `REMINDER_2H` (адрес) — берут `config.VENUE_*`, но тексты содержат бренд в комментах
- `keyboards.py`: `main_menu_kb` иконки (`I.BOT` etc) — тексты кнопок без бренда, но `services_kb` берёт `config.ACTIVITIES` динамически
- `handlers/admin.py`: CRUD активностей — формат ввода `Название, цена, длительность, тип, мин, макс` — не хардкод, но подсказки в `ADMIN_ADD_SERVICE_PROMPT` содержат примеры Portal VR
- `deploy/.env.example` и `deploy/README.md`: домен `portal-vr.example.com`, пути `/opt/portal-vr`, пользователь `portalvr`, `SLOTS_JSON_PATH`
- Не трогать: `db.py`, `middleware.py`, FSM логика проверки слотов, `api_slots.py` (универсальна), `scheduler.py` (интервал 5 мин универсален), премиум эмодзи `emoji_config.py` (ID привязаны к паку, не к бренду)

Чек-лист адаптации: поменять 5 переменных в `.env` + 4 активности в `config.ACTIVITIES` (или через админку) + `VENUE_WORKING_HOURS` — код переписывать не нужно.

## Переиспользование vs изменения
- **Без изменений**: aiogram+SQLAlchemy+SQLite стек, проектная структура, FSM, проверка слотов/двойной записи, уведомления владельцу/клиенту, middleware, scheduler, мониторинг.
- **Изменено**: модель данных (активности + participants + reminder_sent), сценарий FSM (+игроки+подтверждение), тексты/эмодзи VR (премиум), конфигурация (venue, activities, часы в .env/БД), добавлен `api_slots.py` + `SLOTS_JSON_PATH` + `check_and_send_2h_reminders`.
