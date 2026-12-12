# Проверка collector_A2b_v4.1.js

## Статус

- Файл сохранён как `collector_A2b_v4.1.js` без изменений.
- Синтаксис JavaScript проверен через `node --check`: OK.
- Это bookmarklet для выполнения в браузере на странице выдачи Авито.
- Реальный DOM Авито не проверялся: для этого нужна страница выдачи и запуск bookmarklet в браузере.
- JSON-контракт collector сопоставлен с `normalizer.py` на синтетической карточке, повторяющей структуру выхода collector.

## 1. Что collector отдаёт

Collector формирует два файла:

```text
avito_export_YYYY-MM-DD[_query].csv
avito_export_YYYY-MM-DD[_query].json
```

JSON имеет структуру:

```json
{
  "meta": {
    "page_url": "...",
    "query": "...",
    "collected_at": "...",
    "count": 0,
    "method": "A2b_v4.1"
  },
  "cards": []
}
```

Это совместимо с объектным входом `normalizer.py`:

```python
data = {"meta": ..., "cards": [...]}
```

## 2. Поля карточки collector

Collector собирает:

```text
id
title
description
price
priceText
price_unit
price_negotiable
price_list
price_list_more
hidden_services
url
location
promo
availability
rating
reviews
seller
photos_more
photos_visible
viewed
similar_ads
page_url
query
collected_at
raw
```

`normalizer.py` принимает этот формат и нормализует карточки.

## 3. Что нормализатор сохраняет, переименовывает или теряет

### Сохраняется или преобразуется

| Collector | Normalizer |
|---|---|
| `id` | `id` |
| `title` | `title` |
| `description` | `description` |
| `price` | `price` |
| `priceText` | `price_text` |
| `price_unit` | `price_unit` |
| `price_negotiable` | `price_negotiable` |
| `price_list` | `price_list`, с добавлением `price_min` |
| `price_list_more` | `price_list_more` |
| `hidden_services` | `hidden_services` |
| `url` | `url` |
| `location.full` | `location_full` |
| `location.area` | `area` |
| `location.travel_time` | `travel_time` |
| `location.scope` | `scope` |
| `promo` | `promo` |
| `rating` | `rating`, преобразуется в float |
| `reviews` | `reviews`, извлекается первое число |
| `seller.name` | `seller_name` |
| `seller.type` | `seller_type` |
| `seller.badges` | `seller_badges` |
| `seller.url` | `seller_url` |
| `photos_more` | `photos_more` |
| `photos_visible` | `photos_visible` |
| `page_url` | `page_url` |
| `query` | `query` |
| `collected_at` | `collected_at` |

### Теряется в нормализованной карточке

Синтетическая проверка показала, что эти поля collector не попадают в итоговую нормализованную карточку:

```text
availability
viewed
similar_ads
raw
```

Важно: `raw` используется внутри `norm_card()` для сегментации, но не сохраняется в результате. Это означает, что после нормализации нельзя повторно проверить исходный текст карточки без исходного экспорта.

Также вложенные объекты `location` и `seller` заменяются плоскими полями. Это не потеря данных, но меняет контракт.

## 4. CSV и JSON отличаются по полноте прайса

CSV содержит только первые две позиции прайса:

```text
Услуга1, Цена1, Услуга2, Цена2
```

JSON содержит весь массив `price_list`.

Поэтому для аналитики и нормализации нужно использовать **JSON**, а CSV считать кратким просмотром. Если использовать CSV, можно потерять позиции прайса после второй.

## 5. Подтверждённые особенности и риски collector

### 5.1. Цена 0 превращается в null

Код:

```javascript
Number(pm.getAttribute('content')) || null
```

Если цена `0`, результатом будет `null`.

Для платных услуг это может быть нормально, но формально нулевая цена теряется.

### 5.2. Договорная цена может вернуться через normalizer

Collector делает:

```javascript
const negotiable = /договорн/i.test(priceText);
const price = negotiable ? null : ...;
```

Но `normalizer.py` затем может взять цену из `priceText`, если `price == null`.

Итог: договорное объявление может снова получить числовую цену на этапе нормализации. Это нужно согласовать.

### 5.3. Единица цены определяется эвристикой

Код:

```javascript
const um = priceText.match(/за\s*(погонный\s*метр|метр|ед\.?|час|сутки|услугу|точку|шт)|м²|м2/i);
```

Особенности:

- `м²` / `м2` могут совпасть без preceding `за`, потому что альтернатива вынесена из группы;
- `за точку` совпадает, но отдельной ветки для `точка` нет, поэтому итоговая единица станет `услуга`;
- `погонный метр` нормализуется в `метр`;
- если единица не распознана, ставится `услуга`.

Это влияет на аналитику и на проверку `NO_HIDDEN_PRICE_TERMS`, которая зависит от `entry_service.unit`.

### 5.4. Отзывы извлекаются удалением всех нецифровых символов

Код:

```javascript
const reviews = revText ? revText.replace(/[^\d]/g, '') : '';
```

Если в строке несколько чисел, они склеятся. Например:

```text
"4,9 · 123 отзыва" -> "49123"
```

Если `seller-info/summary` содержит только отзывы, это может работать. Но если там есть рейтинг или другие числа, значение будет искажено.

Normalizer затем берёт первое число через `digits()`, но если collector уже склеил цифры, исправить это на этапе нормализации нельзя.

### 5.5. URL собирается через location.origin + href

Код:

```javascript
const url = a ? location.origin + a.getAttribute('href').split('?')[0] : '';
```

Если `href` относительный, это работает. Если `href` абсолютный, может получиться некорректный URL вида:

```text
https://www.avito.ruhttps://www.avito.ru/...
```

Нужно проверить реальный DOM Авито. Более безопасный вариант:

```javascript
new URL(a.getAttribute('href'), location.origin).href.split('?')[0]
```

### 5.6. Запрос берётся только из параметра q

Код:

```javascript
new URLSearchParams(location.search).get('q')
```

Если Авито использует другой параметр или запрос хранится не в URL, collector запишет пустой запрос. Это не ломает экспорт, но ухудшает аналитику по запросам.

### 5.7. Описание берётся из эвристик DOM

Сначала:

```javascript
[class*="bottomBlock"] p
```

Если не найдено, берётся самый длинный `<p>` внутри карточки.

Риск: в описание может попасть не описание услуги, а другой длинный текстовый блок. Реальный DOM нужно проверить на нескольких карточках.

### 5.8. Promo определяется по сырому тексту

Код:

```javascript
const promo = /продвинут/i.test(raw);
```

Это может сработать, если слово встречается не в бейдже продвижения, а в тексте объявления. Для точности лучше искать отдельный маркер продвижения, если он есть в DOM.

### 5.9. viewed определяется по началу raw

Код:

```javascript
const viewed = /^Просмотрено/.test(raw);
```

Если перед этим словом есть другие текстовые узлы, признак не сработает. Это зависит от порядка текста в карточке.

### 5.10. DOM-селекторы хрупкие

Collector зависит от:

```text
data-marker="item"
data-marker="item-title"
data-marker="item-price"
data-marker="price-lists-block"
data-marker="item-location"
data-marker="seller-info/score"
data-marker="seller-info/summary"
class*="sellerInfo"
class*="bottomBlock"
```

При изменении вёрстки Авито часть полей может начать собираться пустыми. Нужен регрессионный тест на реальном экспорте.

## 6. Что нужно проверить на реальной странице

Минимальный чек-лист:

1. Открывается ли страница выдачи с объявлениями.
2. Находит ли collector все карточки через `[data-marker="item"]`.
3. Есть ли у карточек `data-item-id`.
4. Корректно ли собирается `title`.
5. Корректно ли собирается `description`.
6. Корректно ли собирается `priceText` и `price`.
7. Правильно ли определяется `price_unit`.
8. Собирается ли `price_list` полностью в JSON.
9. Собираются ли `hidden_services`.
10. Корректен ли `url`.
11. Корректны ли `location`, `area`, `travel_time`, `scope`.
12. Корректны ли `rating` и `reviews`.
13. Корректно ли определяется `seller`.
14. Не искажаются ли `promo`, `viewed`, `similar_ads`.
15. Совпадает ли `meta.count` с числом карточек.
16. Принимает ли `normalizer.py` реальный JSON без ошибок.
17. Не теряются ли критичные поля после нормализации.

## 7. Рекомендации перед включением в конвейер

1. Получить один реальный экспорт collector JSON.
2. Прогнать его через `normalizer.py`.
3. Сохранить исходный экспорт как неизменяемый снапшот.
4. Решить, нужно ли сохранять `raw`, `availability`, `viewed`, `similar_ads` в нормализованной карточке.
5. Согласовать поведение договорной цены.
6. Исправить или подтвердить эвристику единиц цены, особенно `точка` и `м²`.
7. Проверить извлечение отзывов на реальных строках.
8. Проверить сборку URL на реальных href.
9. Добавить версию collector в отчёт нормализатора.
10. Не использовать CSV как полный источник прайс-листа.

## 8. Итог

`collector_A2b_v4.1.js` синтаксически корректен и по структуре JSON совместим с `normalizer.py`. Основные риски находятся не в синтаксисе, а в DOM-эвристиках: цена, единица цены, отзывы, описание, URL, promo/viewed и потеря части полей при нормализации.

Для завершения проверки нужен реальный экспорт JSON с страницы выдачи Авито.


## Рекомендация 2026-12-01

Для качественных кандидатов конкретики нужны collector-экспорты по конкретным запросам кластеров, а не только общий экспорт без `q`. См. `COLLECTOR_CLUSTER_EXPORT_PLAN.md` и `collector_cluster_queries.tsv`.
