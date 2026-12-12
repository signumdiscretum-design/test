# Отчёт выполнения: профиль, защита фильтра, правила, оркестратор, фразы, конкретика

## 1. Почему A2 прошёл после удаления «в течение дня»

A2 прошёл машинный QA после правок потому что:

1. Фраза `в течение дня` была неподтверждённым фактом и одновременно создавала техническую проблему длины B1.
2. Генератор считает plain text, заменяя HTML-теги пробелами. После `</strong>` перед запятой возникал лишний пробел:
   ```text
   в течение дня , гарантия 1 год
   ```
   Из-за этого B1 считался как 131 символ.
3. После удаления фразы B1 стал:
   ```text
   Ремонт КИПиА и монтаж автоматики для промышленных предприятий Казани. Выезд на осмотр — 6 000 руб., гарантия 1 год.
   ```
   Машинная длина: 115 / 130.
4. `strong` с `V` убран, поэтому жирное стало ближе к проектному правилу.
5. Пять рабочих цен прайса установлены в 12000, `fields_to_fill` очищен.

Итог A2 v2:

```text
passed: true
chars: 1656
bold_share: 9.4%
B1: 115 / 130
```

Важно: машинный QA не доказывает факт «в течение дня». Он проверяет длину, формат и часть правил. Неподтверждённые факты должны убираться или подтверждаться пользователем.

---

## 2. Выполненные задачи

### 2.1. profile.json собран

Создан:

```text
profile.json
```

Источник:

```text
project_passport.json + profile_template.json
```

Добавлено:

- `subject.synonyms`;
- расширенные `industry_markers`;
- `b2c_markers_default`;
- `b2b_markers_default`;
- `specifics.by_cluster`;
- логика выбора типа конкретики;
- `capacity_mode: unlimited`;
- `protected_passport_phrases: true`;
- стратегия фильтра `A+B`.

A1 конкретика утверждена пользователем:

```text
ОВЕН / INVT / Delta
```

A2 оставлено из паспорта:

```text
Siemens / Schneider Electric / ОВЕН
```

A6 сделан смешанный черновик, но требует утверждения:

```text
TSS / SDMO / Cummins / ДГУ / ДЭС / АВР
```

A4 конкретика — приборы из паспорта.

---

### 2.2. Защита паспортных фраз добавлена

Создан новый модуль:

```text
preflight_protected.py
```

Он не заменяет исходный `preflight_filter_v3.py`, а реализует согласованный вариант A+B:

- паспортные фразы защищены от автоматического отсева;
- словари берутся из `profile.json`;
- бытовые маркеры добавлены;
- есть обратная проверка потери паспортных фраз;
- создаётся отчёт `preflight_protected_report.json`.

Прогон на `queries.tsv`:

```text
unique: 138
accepted: 129
parked: 9
intent_check: 10
passport_phrases: 125
protected_hits: 125
missing_protected: []
parked_protected: []
ok: true
```

4 принятые фразы пока не разложены по кластерам:

```text
электрик
электромеханик
инженер электрик
механик электрик
```

Их нужно решить отдельно: это широкие роли, в паспорт они не входили.

---

### 2.3. Таблица соответствия правил сделана

Созданы:

```text
rules_check_map.json
rules_check_map.csv
```

В таблице 40 строк:

- title content rules;
- title format rules;
- title project overrides;
- description content rules;
- description project overrides.

Колонки:

```text
field
rule_id
rule
rule_severity
check_codes
coverage
mode
note
```

Покрытие:

- `covered`;
- `partial`;
- `gap`;
- `manual`;
- `process`.

Главные пробелы:

- T05: контакты/URL/email в заголовке;
- T08: подарок/бонус только с конкретным бесплатным предложением;
- D06: продвиженческие повторы;
- PD03: strong только на ключах/числах;
- PD04: front-loading;
- T11/D11: ФИО и исключение ИП.

---

### 2.4. Оркестратор этапов подготовлен

Создан:

```text
pipeline_orchestrator.py
```

Команды:

```bash
python3 pipeline_orchestrator.py init
python3 pipeline_orchestrator.py preflight
python3 pipeline_orchestrator.py verify
python3 pipeline_orchestrator.py capacity
python3 pipeline_orchestrator.py specifics
python3 pipeline_orchestrator.py qa-a2
python3 pipeline_orchestrator.py status
```

Состояние:

```text
pipeline_state.json
```

Текущий прогон:

```text
preflight: done
verify: done
capacity: done, unlimited
specifics: done
qa-a2: done, passed
```

Ёмкость больше не ограничивает количество объявлений:

```text
capacity_mode: unlimited
```

Это не означает, что дефицитные кластеры можно генерировать без фраз. Они остаются `awaiting_phrases`.

---

### 2.5. Шаблон additional_queries.tsv подготовлен

Создан:

```text
additional_queries.template.tsv
```

Формат:

```text
cluster_id<TAB>query<TAB>frequency
```

Также сохранён присланный набор:

```text
additional_queries_submitted.tsv
```

И отчёт маршрутизации:

```text
additional_queries_review.json
```

---

### 2.6. Автоматизация бренд-кандидатов подготовлена

Создан:

```text
brand_candidates.py
```

Запуск:

```bash
python3 brand_candidates.py \
  --profile profile.json \
  --passport project_passport.json \
  --normalized avito_export_2026-12-01_normalized.json \
  --out brand_candidates_auto.json
```

Результат:

```text
brand_candidates_auto.json
```

Логика:

```text
normalized collector cards
→ сопоставление карточек с кластером
→ извлечение брендов/оборудования/материалов
→ выбор типа конкретики по кластеру
→ top-3 кандидата
→ статус requires_user_approval
```

Тип конкретики выбирается не всегда как бренды:

| Кластер | Тип |
|---|---|
| A1 | brands |
| A2 | brands |
| A3 | equipment |
| A4 | equipment |
| A5 | brands_or_equipment |
| A6 | mixed |
| A7 | brands_or_components |
| A8 | brands_or_cnc |
| A9 | equipment_types |
| A10 | brands_or_fixture_types |
| A11 | materials_or_equipment |
| A12 | brands_or_motor_types |
| A13 | brands |
| A14 | brands_or_equipment |
| A15 | equipment_types |

Важно: текущий реальный экспорт был без запроса, поэтому автоматическое сопоставление карточек с кластерами пока слабое. Для качественных кандидатов нужны collector-экспорты по конкретным запросам кластеров.

---

## 3. Дополнительные фразы: что сделано

Присланные фразы сохранены и разобраны.

### Важно: блок A12 фактически относится к A14

Вы прислали блок под заголовком A12:

```text
ремонт вулканов
ремонт систем вентиляции
ремонт вентиляции
установка электрокалорифера
установка калориферов
```

По содержанию это вентиляция и электронагрев, то есть A14, а не электродвигатели A12.

Я не стал молча записывать это в A12. Создана маршрутизация:

```text
submitted_cluster: A12
suggested_cluster: A14
```

Отчёт:

```text
additional_queries_review.json
```

### Предложение по добавлению фраз

Создан черновик:

```text
cluster_additions_proposed.json
```

Он не перезаписывает паспорт.

Предварительный эффект:

| Кластер | Было | Добавлено | Стало | Ещё нужно |
|---|---:|---:|---:|---:|
| A3 | 4 | 11 | 15 | 0 |
| A6 | 5 | 19 | 24 | 0 |
| A10 | 6 | 9 | 15 | 0 |
| A14 | 5 | 4 | 9 | 0 |
| A15 | 5 | 9 | 14 | 0 |

A14: 3 фразы про вулканы отправлены в ручную сверку, потому что это может быть отопительное оборудование, а не промышленная вентиляция.

A6: `генератор в доме монтаж` исключён как B2C-кандидат.

A12 остаётся дефицитным, потому что присланный блок A12 по смыслу относится к A14.

---

## 4. Что нужно подтвердить пользователю

### 4.1. Маршрутизация A12 → A14

Подтвердите, что блок:

```text
ремонт вулканов
ремонт систем вентиляции
ремонт вентиляции
установка калориферов
```

относится к A14, а не к A12.

### 4.2. Вулканы

Нужно решить, обслуживаете ли вы тепловентиляторы/калориферы типа «Вулкан».

Если да — добавить в A14.
Если нет — исключить.

### 4.3. A6 mixed

Подтвердите смешанный список конкретики A6 или пришлите свой:

```text
TSS
SDMO
Cummins
ДГУ
ДЭС
АВР
```

### 4.4. Широкие роли

Нужно решить, что делать с:

```text
электрик
электромеханик
инженер электрик
механик электрик
```

Варианты:

- исключить как профессии;
- добавить в A11 как роли промышленного электромонтажа;
- отправить на E5b/ручную сверку.

### 4.5. Добавление фраз в паспорт

Черновик добавлений готов, но паспорт пока не перезаписан.

Нужно подтвердить:

```text
применить cluster_additions_proposed.json к project_passport.json
```

или сначала прислать исправленные частоты/маршрутизацию.

---

## 5. Что дальше

Ближайшие шаги:

1. Подтвердить A12 → A14.
2. Подтвердить или исключить вулканы.
3. Подтвердить A6 mixed.
4. Решить широкие роли.
5. Применить добавления фраз к паспорту.
6. Собрать collector-экспорты по кластерным запросам для конкретики.
7. Сгенерировать/проверить следующие карточки.
8. Когда текстовая часть будет готова — запросить `avito_photo_rules.json`.


---

## Обновление после подтверждений пользователя — 2026-12-01

Выполнено:

1. Создан `A2_final_v3.html`: «в течение дня» возвращён как срок **выезда на осмотр**, без strong. B1 = 130/130, chars = 1671.
2. Созданы `result_A2_v3.json` и `A2_machine_qa_v3.json`; QA passed.
3. Применён `cluster_additions_proposed.json` к `project_passport.json`; бэкап: `project_passport.backup_before_additions.json`.
4. В A14 добавлены 3 фразы «вулкан»; блок, присланный как A12, маршрутизирован в A14.
5. A6 mixed утверждён и записан: TSS/SDMO/Cummins/ДГУ/ДЭС/АВР.
6. Исключены профессии: электрик, электромеханик, инженер электрик, механик электрик.
7. Защищённый предфильтр: accepted 125, parked 13, intent_check 8; все 125 паспортных фраз, присутствующих в текущем TSV, защищены. Новые паспортные фразы, отсутствующие в TSV, отмечены как `missing_from_input` и не блокируют пакет.
8. Capacity unlimited: ready 13, awaiting_phrases 2.
9. Зафиксированы пробелы правил: `RULES_GAPS_EXPLAINED.md`.
10. Зафиксирована рекомендация по collector: `COLLECTOR_CLUSTER_EXPORT_PLAN.md`, `collector_cluster_queries.tsv`.

Текущий контроль паспорта:

```json
{"ads": 15, "phrases": 180, "freq_sum": 1076096}
```

A12 остаётся дефицитным: 4 фразы, текст не писать.
