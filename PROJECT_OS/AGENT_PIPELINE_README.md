# AGENT PIPELINE — воспроизводимый артефакт действий агента

Этот пакет позволяет повторить всё, что делал агент в чате, детерминированно и без LLM:
применение подтверждённых решений → защищённый предфильтр → шлюз информации → сборка утверждённых карточек → машинный QA → финализация/антиспам → артефакты → переносимый ZIP.

## Быстрый старт
```bash
python3 agent_pipeline.py all
```
или по этапам:
```bash
python3 agent_pipeline.py apply-decisions   # применить decisions.json (цены, заголовки, бренды, интент, политики)
python3 agent_pipeline.py preflight         # защищённый предфильтр A+B (паспортные фразы не теряются)
python3 agent_pipeline.py gate              # шлюз: можно ли запускать (info_gate_report.json)
python3 agent_pipeline.py compose           # собрать только утверждённые и готовые кластеры
python3 agent_pipeline.py qa                # повторный QA всех result_*.json
python3 agent_pipeline.py finalize          # сверка, антиспам, предпросмотр, отчёт
python3 agent_pipeline.py artifact          # PROJECT_ARTIFACT.html/json + APPROVAL_CONSOLE.html
python3 agent_pipeline.py bundle            # AGENT_PIPELINE_BUNDLE.zip
python3 agent_pipeline.py status            # контроль паспорта + шлюз + утверждённые заголовки
```

## Что автоматизировано
- Цены всех работ 12000, входная 6000; источник цен — только пользователь (`decisions.json`).
- Исключённые профессии, срок «в течение дня» только для выезда на осмотр.
- Интент A1 service-only, товарные головы паркованы; объединение A4→A3.
- Утверждённые бренды A1/A2/A6 и приборы A3.
- Защищённый предфильтр, шлюз запуска, детерминированный композер, QA, антиспам.
- Генерация артефакта и панели утверждений, упаковка в ZIP.

## Что требует пользователя (не автоматизируется)
- Утверждение заголовков остальных кластеров, брендов A5, решение по A12/A13.
- Фото-правила `avito_photo_rules.json` (этап фото/выгрузки).
- Сбор кандидатов брендов из рынка (web) и подтверждение обслуживания.
- Выгрузка на площадку и фото-сверка.

Шлюз `info_gate` блокирует запуск, пока не закрыты все вопросы. `compose` собирает только утверждённые и готовые кластеры; `--force` обходит частичную готовность (осторожно).

## Ключевые файлы
- `agent_pipeline.py` — единый оркестратор.
- `apply_decisions.py`, `decisions.json` — подтверждённые решения.
- `compose_cards.py`, `spec_curated.py`, `avito_ad_gen_v3.py` — сборка и QA.
- `info_gate.py`, `required_info_registry.json` — шлюз запуска.
- `preflight_protected.py`, `platform_checks.py`, `normalizer.py` — фильтры/проверки.
- `finalize_batch.py` — финальная сверка/антиспам/отчёт.
- `build_artifact.py`, `build_approval_console.py` — артефакты.
- `project_passport.json`, `profile.json`, `queries.tsv`, `texts_archive_v2.json` — данные.

## Примечание
Оригинальные вложения пользователя не изменяются; правки применяются к рабочим копиям/новым файлам. Правила площадки выше проектных.
