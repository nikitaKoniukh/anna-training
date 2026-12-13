# Тренировки Ани → Garmin

Тель-Авивский марафон 26.02.2027. Без расписания: всё по запросу Никиты в чате с Claude.

```
Никита: «посмотри Анины тренировки»  → Claude коммитит requests/sync → sync.yml тянет Garmin → data/
Claude: разбор → reports/ + черновики drafts/<дата>.json → показывает Никите
Никита: «утверждаю»                  → Claude переносит в workouts/ → push-workout.yml ставит в календарь Garmin → Forerunner 570
```

| Путь | Что |
|---|---|
| `plan/current.md` | план |
| `coach/COACH.md` | инструкция тренеру |
| `drafts/` | черновики тренировок (на часы не уходят) |
| `workouts/` | утверждённые тренировки (уходят на часы) |
| `logs/pushed.jsonl` | что отправлено |
| `data/` | данные Garmin |
| `hub/` | sync / workout_builder / push_workout (из training-hub), `review` — сводка по неделям |

## Настройка (один раз)

1. **Токены Garmin Ани** (нужны её логин, пароль и код MFA, на Mac):
   ```bash
   git clone https://github.com/nikitaKoniukh/anna-training && cd anna-training
   python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
   python scripts/bootstrap_login.py --set-secret nikitaKoniukh/anna-training
   ```
   Пароль используется один раз, в секрет `GARMIN_TOKENS` попадают только OAuth-токены.
2. **Ротация токенов:** секрет `GH_PAT` — fine-grained PAT с доступом к `anna-training`, Permissions → Secrets: Read and write.
3. Проверка: Actions → *Sync* → Run workflow → коммит с `data/daily/<сегодня>.json`.
