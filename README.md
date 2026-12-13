# Project OS — конвейер подготовки объявлений (Avito)

Детерминированный, воспроизводимый без LLM конвейер: применение подтверждённых решений →
защищённый предфильтр → шлюз информации (info-gate) → сборка утверждённых карточек →
машинный QA → финализация/антиспам → артефакты → переносимый ZIP.

Всё на чистом Python stdlib — зависимостей для запуска нет.

## 🚀 Быстрый старт

```bash
make status     # состояние шлюза и этапов конвейера
make all        # полный прогон: decisions -> preflight -> gate -> compose -> qa -> finalize -> artifact -> bundle
make serve      # веб-консоль Project OS -> http://localhost:8000
make check      # проверка синтаксиса/импортов всех скриптов (то же гоняет CI)
```

Единая точка входа — `scripts/os_cli.py` (Makefile просто оборачивает её):

```bash
python3 scripts/os_cli.py status
python3 scripts/os_cli.py run <stage>     # apply-decisions | preflight | gate | compose | qa | finalize | artifact | bundle | all
python3 scripts/os_cli.py serve           # запуск веб-консоли
python3 scripts/os_cli.py console         # пересборка статического OS_CONSOLE.html
python3 scripts/os_cli.py check           # self-check окружения
```

## 🖥 Project OS Console (веб-интерфейс)

`console/console_server.py` — локальная панель управления на stdlib (`make serve`, порт 8000):

| Раздел | Что делает |
|---|---|
| **Dashboard** | Статус info-gate (РАЗРЕШЁН/ЗАБЛОКИРОВАН), счётчики утверждений/карточек, таблица этапов с отметками времени |
| **Approvals** | Утверждённые заголовки со статусом QA, ожидающие решения; кнопка «утвердить» пишет в `data/approval_decisions.json` / `approved_titles.json` |
| **Cards** | Превью финальных карточек (`data/cards/*_final.html`) в iframe с выбором кластера |
| **Run** | Запуск любого этапа кнопкой с живым логом (опрос API каждые 2 c); защита от параллельных запусков |

Статические версии интерфейсов — в `console/` (`OS_CONSOLE.html`, `APPROVAL_CONSOLE.html`, `CARDS_BATCH_PREVIEW.html`, `PROJECT_ARTIFACT.html`).

## ⚙️ Этапы конвейера

| Этап | Команда | Назначение |
|---|---|---|
| 1. apply-decisions | `make all` / `run apply-decisions` | Применить `data/decisions.json` (цены, заголовки, бренды, интент, политики) |
| 2. preflight | `run preflight` | Защищённый предфильтр A+B — паспортные фразы не теряются |
| 3. gate | `make gate` | Шлюз запуска: блокирует конвейер, пока не закрыты все вопросы (`info_gate_report.json`) |
| 4. compose | `make compose` | Сборка только утверждённых и готовых кластеров (`--force` обходит частичную готовность — осторожно) |
| 5. qa | `make qa` | Машинный QA всех `result_*.json` |
| 6. finalize | `run finalize` | Сверка, антиспам, предпросмотр, отчёт |
| 7. artifact | `make artifact` | `PROJECT_ARTIFACT.html/json` + панель утверждений |
| 8. bundle | `make bundle` | Переносимый ZIP-архив результатов |

Каждая стадия логируется в `data/pipeline_state.json` (кто/когда/успех/детали) — эти данные видит Dashboard консоли.

### Автоматизировано
- Цены всех работ 12000, входная 6000; источник цен — только пользователь (`decisions.json`).
- Исключённые профессии; срок «в течение дня» только для выезда на осмотр.
- Интент A1 service-only, товарные головы паркованы; объединение A4→A3.
- Утверждённые бренды A1/A2/A6 и приборы A3; защищённый предфильтр; детерминированный композер; QA и антиспам.

### Требует участия человека
- Утверждение заголовков остальных кластеров, брендов A5, решение по A12/A13 (удобно через раздел Approvals).
- Фото-правила `avito_photo_rules.json` (этап фото/выгрузки).
- Сбор кандидатов брендов из рынка и подтверждение обслуживания.
- Выгрузка на площадку и фото-сверка. Правила площадки выше проектных.

## 📁 Структура репозитория

```
scripts/    код конвейера (21 скрипт)
            ├─ os_cli.py             единая CLI-точка входа
            ├─ paths.py              единая карта путей (resolve()) — все скрипты идут через неё
            └─ agent_pipeline.py     оркестратор стадий
console/    веб-интерфейсы + console_server.py (панель Project OS)
data/       паспорт, правила, решения, cards/, qa/, prompts/, exports/, pipeline_state.json
docs/       отчёты и регламенты по этапам (AGENT_PIPELINE_README.md — основной)
reports/    отчёты прогонов
runs/       рабочие директории прогонов (в .gitignore)
.github/    workflows/ci.yml — автопроверки на каждый push
```

## ✅ CI

GitHub Actions (`.github/workflows/ci.yml`) на каждый push:
1. компиляция (`compileall`) и проверка импортов всех скриптов;
2. smoke-тест конвейера: `os_cli.py check` + прогон стадии `gate` с логированием PASS/FAIL.

## 🔧 Требования

Python ≥ 3.9, внешних зависимостей нет. `requirements.txt` — опционально (для расширения/линтинга).

## 📚 Документация

- `docs/AGENT_PIPELINE_README.md` — полное описание конвейера и ключевых файлов
- `docs/INFO_GATE_RULES.md` — правила шлюза
- `docs/STAGE_INSTRUCTIONS.md` — инструкции по этапам
- Остальные `docs/*.md` — отчёты ревизий и QA по каждой стадии

> Примечание: оригинальные вложения пользователя не изменяются; правки применяются к рабочим копиям/новым файлам.
