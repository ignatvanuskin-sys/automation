# n8n интеграция — свободные слоты (единый источник правды)

Цель: автопостинг "Свободные слоты на сегодня" в канал читает данные **из бота**, а не из отдельного списка.

## Архитектура
```
Telegram-бот (Portal VR)
  ├── storage.get_free_slots_data(date, activity)  # единый расчет
  ├── storage.write_slots_json(date)                # пишет SLOTS_JSON_PATH
  └── api_slots.py (aiohttp routes)                 # HTTP API
          ↑ оба используют один и тот же расчет занятости
n8n workflow "Свободные слоты"
  └── HTTP Request → GET http://bot:PORT/api/slots/today
  └── Telegram Send Message → канал Portal VR
```

## HTTP API (когда бот запущен)

| Endpoint | Описание | Пример |
|----------|----------|--------|
| `GET /api/slots/today` | Сегодня, опционально `?activity=VR%20Шутер` | `curl http://localhost:8080/api/slots/today` |
| `GET /api/slots?date=2026-08-23&activity=Командная%20игра` | Произвольная дата и активность (фильтр по длительности) | |
| `GET /slots.json` | Алиас файла | |
| `GET /api/slots/file` | То же | |
| `GET /health`, `/metrics` | Healthcheck | |

**Ответ**:
```json
{
  "date": "2026-08-23",
  "venue": "Portal VR",
  "activity": "VR Шутер",
  "free_slots": ["10:00", "10:30", "11:00", "14:00"],
  "busy_slots": ["12:00", "12:30"],
  "total_slots": 23,
  "generated_at": "2026-08-23T09:00:00+05:00",
  "week_overview": {
    "2026-08-23": ["10:00", ...],
    "2026-08-24": [...]
  }
}
```

В file-версии `week_overview` на 7 дней дополнительно.

## Файл
- Путь: `SLOTS_JSON_PATH` в `.env` (default `/tmp/portal_vr_slots.json`).
- Обновляется при: `save_booking`, `cancel_booking`, `remind_cancel` и по `GET /api/slots*` (для консистентности).
- Если n8n и бот на одном хосте (Docker volume) — можно читать файл. Иначе — HTTP.

## Настройка n8n

1. **Docker compose / Railway**: убедись, что `WEBHOOK_HOST=0.0.0.0`, `WEBHOOK_PORT=8080` (или `PORT`) открыт внутри сети. Если n8n и бот в одном docker-compose — используй `http://portal-vr:8080/api/slots/today`.

2. **Workflow**:
   - **Trigger**: Schedule Trigger `Every day at 08:00 Asia/Almaty`
   - **HTTP Request**:
     - URL: `http://portal-vr:8080/api/slots/today`
     - Method: GET
     - Response: JSON
   - **Function / Set**: сформировать текст поста
     ```javascript
     const d = $json;
     const free = d.free_slots.join(', ') || 'нет свободных слотов';
     return {
       text: `🎮 Portal VR — свободные слоты на ${d.date} 🕶️\n\n⏰ ${free}\n\nБронируй: @PortalVR_bot`
     };
     ```
   - **Telegram**: Send Message to channel `@portal_vr_channel`
   - **Optional**: для активностей — второй HTTP Request с `?activity=Командная%20игра`.

3. **Проверка**:
   ```bash
   curl http://localhost:8080/api/slots/today | jq
   cat /tmp/portal_vr_slots.json | jq .free_slots
   # сделай бронь в боте → снова curl → занятый слот должен уйти из free в busy
   ```

## Почему не два списка
Раньше n8n мог иметь свой статический список слотов. Теперь `storage.get_free_slots_data` — единственное место, где считается занятость (`booking_slots` + `slot_locks` + `unavailable_periods` + `booking_time_is_far_enough` + `booking_range_fits_working_day`). И API, и файл, и клавиатуры бота используют его.

## Переменные окружения
- `SLOTS_API_ENABLED=true` — поднять HTTP даже в `BOT_MODE=polling` (mini-server на `WEBHOOK_PORT`).
- `SLOTS_JSON_PATH` — куда писать файл.

## Troubleshooting
- n8n получает 404 — бот не запущен или `WEBHOOK_PORT` не совпадает.
- `free_slots` пустой — проверь `WORKING_HOURS` и `TIME_SLOTS` в config, `unavailable_periods`.
- Файл не обновляется — проверь права на `SLOTS_JSON_PATH` и логи `write_slots_json`.
