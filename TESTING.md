# Тестування проєкту «Кубик»

Лабораторна робота 07 «Написання unit та integration тестів».
Проєкт — магазин настільних ігор на Flask + SQLite з REST API з лабораторних 05–06.

## Підсумок

| Показник | Значення |
|----------|----------|
| Unit тести | **54** (4 файли у `tests/unit/`) |
| Integration тести | **40** (3 файли у `tests/integration/`) |
| E2E (браузерні) тести | **8** (`tests/e2e/`, Playwright, запускаються окремо) |
| Результат | усі 102 тести проходять |
| Покриття коду | **100 %** рядків і розгалужень (`pytest-cov`, поріг у `.coveragerc` — 80 %) |

> Кількість рахується так, як її показує `pytest`: кожен набір параметрів `@pytest.mark.parametrize` — окремий тест.

## Як запустити

```bash
pip install -r requirements-dev.txt        # Flask, pytest, pytest-cov, playwright

pytest                                     # unit + integration (E2E пропускаються, див. pytest.ini)
pytest -v                                  # з назвою кожного тесту
pytest -m unit                             # лише unit
pytest -m integration                      # лише integration
pytest --cov --cov-report=term-missing     # з покриттям коду
pytest --cov --cov-report=html             # HTML-звіт у htmlcov/index.html

python -m playwright install chromium      # один раз — браузер для E2E
pytest -m e2e -v                           # браузерні тести сторінки /api-demo
```

Скриншоти нижче створює скрипт `python scripts/make_test_screenshots.py`: він сам запускає pytest, тож на знімках актуальний результат.

## Структура тестів

```
pytest.ini                  # testpaths, pythonpath, маркери unit / integration / e2e
.coveragerc                 # що міряти (без tests/ і scripts/), гілки, поріг 80 %
tests/
├── conftest.py             # fixtures: app (окрема тестова БД), client, product, catalog
├── factories.py            # тестові дані: VALID_PRODUCT, make_product(**зміни)
├── unit/
│   ├── test_validation.py      # validate_product — без Flask і без бази
│   ├── test_stats.py           # compute_stats — чиста функція статистики
│   ├── test_models_helpers.py  # row_to_dict, now, білий список сортування
│   └── test_app_factory.py     # create_app: звідки береться шлях до БД
├── integration/
│   ├── test_api.py         # REST API /api/products: коди 200/201/400/404/405, пошук, CORS
│   ├── test_stats_api.py   # GET /api/stats разом із базою
│   └── test_pages.py       # HTML-сторінки та статика
└── e2e/
    ├── live_server.py      # живий сервер у потоці для браузера
    └── test_e2e.py         # сценарії користувача в Chromium
```

### Окрема тестова база даних

Fixture `app` у `tests/conftest.py` створює застосунок з `{'TESTING': True, 'DATABASE': tmp_path / 'test.sqlite'}`.
`tmp_path` — вбудована fixture pytest, яка дає **нову порожню теку для кожного тесту**, тому:

- робоча `db.sqlite` ніколи не змінюється;
- тести не залежать один від одного і їх можна запускати в будь-якому порядку;
- кожен тест починає з відомого стану (порожній каталог або дані з fixture `product` / `catalog`).

Fixture `catalog` додає три товари з різними категоріями, цінами й наявністю — на цих даних зручно перевіряти статистику:

| Назва | Ціна | Категорія | В наявності |
|-------|-----:|-----------|:-----------:|
| Каркасон | 1150 | Сімейні | так |
| Пандемія | 1490 | Кооперативні | так |
| Тераформування Марса | 2350 | Стратегії | ні |

Звідси очікувані значення: усього 3, в наявності 2, мінімум 1150, максимум 2350, вартість складу 1150 + 1490 = **2640** (товар, якого немає, не рахується).

### Схема AAA

Нові тести поділено на три частини коментарями:

```python
def test_stats_change_after_delete(client, catalog):
    # Arrange — найдорожчий товар із підготовленого каталогу
    expensive = max(catalog, key=lambda p: p['price'])
    # Act — видаляємо його і просимо статистику
    client.delete(f'/api/products/{expensive["id"]}')
    body = client.get('/api/stats').get_json()
    # Assert — товарів стало менше, максимум ціни змінився
    assert body['total'] == 2
    assert body['max_price'] == 1490
```

## Unit тести

Unit тести перевіряють одну функцію окремо від Flask, HTTP і бази даних. Тому вони виконуються за мілісекунди, а помилка одразу вказує на конкретну функцію.

### `tests/unit/test_validation.py` — функція `validate_product` (36 тестів)

| Тест | Що перевіряє | Очікуваний результат |
|------|--------------|----------------------|
| `test_valid_product_has_no_errors` | коректний товар | помилок немає, повертаються очищені дані |
| `test_spaces_are_trimmed_in_text_fields` | пробіли на початку/в кінці назви, гравців, опису | пробіли прибрано |
| `test_price_is_rounded_to_two_decimals_and_becomes_float` | ціна `499.999` | `500.0`, тип `float` |
| `test_optional_fields_get_default_values` | лише обов'язкові поля | `players=''`, `description=''`, `in_stock=True` |
| `test_boundary_values_are_accepted` ×9 | **граничні значення, які мають проходити**: назва рівно 2 і рівно 80 символів, ціна `0`, `0.01` і `100000`, гравці 20 символів, порожній опис, опис 500 символів, `in_stock=False` | помилок немає |
| `test_invalid_field_returns_error_for_that_field` ×18 | **негативні сценарії**: порожня назва, лише пробіли, `None`, 1 символ (на 1 менше мінімуму), 81 символ (на 1 більше максимуму); ціна `-0.01`, `100000.01`, `10¹²`, рядок `'100'`, `True`, `None`; невідома і порожня категорія; гравці числом і 21 символ; опис 501 символ; `in_stock` рядком і числом `1` | `None` замість даних, помилка **лише** в зіпсованому полі з потрібним текстом |
| `test_all_errors_are_reported_at_once` | зіпсовано три поля одразу | повернуто всі три помилки, а не лише першу |
| `test_body_that_is_not_json_object_is_rejected` ×4 | тіло `None`, список, рядок, число | помилка «Тіло запиту має бути JSON-об'єктом» |

### `tests/unit/test_stats.py` — функція `compute_stats` (11 тестів)

| Тест | Що перевіряє | Очікуваний результат |
|------|--------------|----------------------|
| `test_empty_catalog_has_zero_counts_and_no_prices` | порожній каталог (граничний випадок) | лічильники 0, ціни `None` (а не 0 — щоб не вводити в оману), вартість 0 |
| `test_counts_and_prices_for_mixed_catalog` | каталог з товарами в наявності і без | правильні `total`, `in_stock`, `out_of_stock`, мінімум, максимум |
| `test_stock_value_counts_only_items_in_stock` | вартість складу | рахуються лише товари в наявності |
| `test_categories_are_counted_and_sorted_by_name` | розподіл за категоріями | лічильники правильні, ключі відсортовано |
| `test_average_price_is_rounded_to_two_decimals` ×6 | середня ціна для `[10]`, `[0, 0]`, `[1, 2]`, `[0.1, 0.2]`, `[1, 1, 2]`, `[100000, 100000]` | `10`, `0`, `1.5`, `0.15`, `1.33`, `100000` — округлення до копійок |
| `test_input_list_is_not_modified` | функція не змінює переданий список | вхідні дані незмінні |

### `tests/unit/test_models_helpers.py` — допоміжні функції `models.py` (5 тестів)

| Тест | Що перевіряє | Очікуваний результат |
|------|--------------|----------------------|
| `test_row_to_dict_turns_in_stock_into_bool` ×2 | SQLite зберігає `in_stock` як 0/1 | у JSON іде справжній `True` / `False` |
| `test_now_returns_database_timestamp_format` | формат часу для `created_at` | `РРРР-ММ-ДД ГГ:ХХ:СС` |
| `test_sort_options_contain_only_safe_sql_fragments` | білий список сортування | лише безпечні фрагменти SQL (захист від SQL-ін'єкції) |
| `test_categories_have_no_duplicates` | список категорій | без повторів |

### `tests/unit/test_app_factory.py` — фабрика `create_app` (2 тести)

| Тест | Що перевіряє | Очікуваний результат |
|------|--------------|----------------------|
| `test_database_path_comes_from_environment` | без параметрів шлях до БД береться зі змінної `DATABASE` | використано шлях зі змінної, файл бази створено |
| `test_config_argument_overrides_environment` | переданий `config` важливіший за змінну середовища | використано шлях із `config` |

## Integration тести

Integration тести надсилають справжні HTTP-запити через `app.test_client()` і проходять весь ланцюжок: маршрут Flask → валідація → SQL → тестова база SQLite → JSON-відповідь.

### `tests/integration/test_api.py` — REST API (32 тести)

| Тест | Запит | Очікуваний код |
|------|-------|:--------------:|
| `test_health_returns_ok` | `GET /api/health` | 200 |
| `test_meta_contains_categories_and_limits` | `GET /api/meta` | 200 |
| `test_empty_list_returns_empty_array` | `GET /api/products` (порожня БД) | 200, `[]` |
| `test_create_product_returns_201_with_location` | `POST /api/products` | **201** + заголовок `Location` |
| `test_created_product_appears_in_list` | `POST`, потім `GET /api/products` | 200, товар у списку |
| `test_create_trims_spaces` | `POST` з пробілами навколо назви | 201, пробіли прибрано |
| `test_create_rejects_invalid_field` ×10 | `POST` з порожньою / короткою / довгою назвою, ціною `-1`, `'100'`, `True`, `100001`, невідомою категорією, довгим описом, `in_stock='так'` | **400** + помилка у `fields` |
| `test_create_rejects_non_json_body` | `POST` з текстом замість JSON | **400** |
| `test_get_existing_product_returns_200` | `GET /api/products/<id>` | 200, той самий товар |
| `test_get_missing_product_returns_404_json` | `GET /api/products/999` | **404** `{"error": "Товар не знайдено"}` |
| `test_update_product` | `PUT /api/products/<id>` з новою ціною `999.5` | 200, ціну змінено |
| `test_update_missing_product_returns_404` | `PUT /api/products/999` | **404** |
| `test_update_with_invalid_data_returns_400` | `PUT` з некоректними даними | **400** |
| `test_delete_product` | `DELETE /api/products/<id>`, потім `GET` | **204**, потім 404 — товару більше немає |
| `test_delete_missing_product_returns_404` | `DELETE /api/products/999` | **404** |
| `test_search_and_category_filter` | `GET /api/products?search=епідем` і `?category=Сімейні` | 200, лише відповідні товари |
| `test_sort_by_price` | `GET /api/products?sort=price_asc` / `price_desc` | 200, `[100, 500, 900]` / `[900, 500, 100]` |
| `test_unknown_sort_and_category_return_400` | `?sort=drop` / `?category=Нема` | **400** |
| `test_search_is_safe_against_sql_injection` | `?search=' OR 1=1 --` | 200, `[]` — рядок шукається як текст, а не виконується як SQL |
| `test_unknown_api_route_returns_json_404` | `GET /api/unknown` | **404** `{"error": "Ресурс не знайдено"}` |
| `test_wrong_method_returns_json_405` | `PATCH /api/products` | **405** у форматі JSON |
| `test_cors_header_present_for_api` | `GET /api/products` з `Origin` | заголовок `Access-Control-Allow-Origin` |
| `test_cors_not_applied_to_html_pages` | `GET /` з `Origin` | заголовка CORS немає |

### `tests/integration/test_stats_api.py` — `GET /api/stats` (4 тести)

| Тест | Запит | Очікуваний результат |
|------|-------|----------------------|
| `test_stats_for_empty_database` | `GET /api/stats` на порожній БД | 200, `total = 0`, `avg_price = null` |
| `test_stats_reflect_products_in_database` | `GET /api/stats` з fixture `catalog` | 200, 3 / 2 / 1, мінімум 1150, максимум 2350, вартість 2640 |
| `test_stats_change_after_delete` | `DELETE`, потім `GET /api/stats` | 200, `total = 2`, максимум 1490 |
| `test_stats_after_update_of_stock_flag` | `PUT … in_stock=false`, потім `GET /api/stats` | 200, в наявності 0, вартість 0 |

### `tests/integration/test_pages.py` — сторінки сайту (4 тести)

| Тест | Запит | Очікуваний код |
|------|-------|:--------------:|
| `test_pages_render` | `GET /`, `/api-demo`, `/about` | 200 |
| `test_api_demo_contains_required_elements` | `GET /api-demo` | 200, є форма, список, пошук, діалог |
| `test_unknown_page_returns_html_404` | `GET /no-such-page` | **404**, HTML-сторінка помилки |
| `test_static_files_served` | `GET /static/js/…`, `/static/css/…` | 200 |

## E2E тести (додатково)

`tests/e2e/test_e2e.py` — 8 браузерних сценаріїв у Chromium через Playwright на живому сервері з окремою базою:
завантаження списку з API, блокування некоректної форми у браузері, додавання, редагування, видалення з підтвердженням, пошук, захист від XSS (введений HTML показується як текст), зрозуміле повідомлення, коли сервер зупинено.
Вони повільніші (≈13 с проти ≈1 с), тому за замовчуванням вимкнені в `pytest.ini` (`addopts = -m "not e2e"`) і запускаються командою `pytest -m e2e`.

## Результати

### `pytest -v`

![Результат pytest -v](docs/screenshots/pytest-v.png)

### Звіт про покриття (pytest-cov)

![Покриття в терміналі](docs/screenshots/coverage-terminal.png)

![HTML-звіт покриття](docs/screenshots/coverage-html.png)

Перший замір показав **98,85 %** і два непокриті місця:

- `routes/api.py`, рядок 90 — успішна відповідь `GET /api/products/<id>`: перевірявся лише випадок 404, а 200 — ні → додано `test_get_existing_product_returns_200`;
- `app.py`, гілка 25→29 — `create_app()` без параметрів (шлях до БД зі змінної середовища) → додано `tests/unit/test_app_factory.py`.

Після цього покриття — **100 %** рядків і розгалужень.

### `pytest -m e2e -v`

![E2E тести](docs/screenshots/pytest-e2e.png)

### GitHub Actions

Файл `.github/workflows/tests.yml` запускає на кожен push і pull request: встановлення залежностей → `pytest -v --cov` → встановлення Chromium → `pytest -m e2e`.

## Висновки

1. Написано 54 unit і 40 integration тестів (плюс 8 E2E з попередньої роботи). Unit тестів більше, ніж integration, як і має бути за пірамідою тестування.
2. Перевірено не лише успішні сценарії, а й помилкові: некоректні дані (400), неіснуючий ресурс (404), неправильний метод (405), тіло не у форматі JSON, спроба SQL-ін'єкції.
3. Граничні значення перевірено з обох боків межі: рівно на межі (має проходити) і на одиницю за нею (має падати). Наприклад, назва 2 і 80 символів — так, 1 і 81 — ні; ціна 0 і 100000 — так, −0,01 і 100000,01 — ні.
4. Завдяки `@pytest.mark.parametrize` 49 перевірок записано шістьма функціями; у виводі `pytest -v` видно, на якому саме значенні тест упав.
5. Integration тести працюють з окремою тимчасовою базою на кожен тест, тож робоча база не змінюється, а тести не впливають один на одного.
6. Замір покриття знайшов реальну прогалину (успішний `GET /api/products/<id>` не перевірявся). Водночас 100 % покриття не означає, що помилок немає: воно показує лише, що рядок виконувався, а не що результат перевірено правильно. Тому в тестах перевіряються конкретні значення, а не лише коди відповідей.

## Відповіді на контрольні запитання

**1. Різниця між unit та integration тестами.**
Unit тест перевіряє одну функцію окремо від решти системи: `test_price_is_rounded_to_two_decimals_and_becomes_float` викликає лише `validate_product`, без Flask і бази. Integration тест перевіряє, як частини працюють разом: у `test_stats_change_after_delete` виконуються HTTP-запити, маршрут, SQL, база і `compute_stats`. Unit тест точно вказує, яка функція зламалась; integration тест показує, що зв'язки між частинами працюють.

**2. Схема AAA.**
Arrange — підготовка даних, Act — одна дія, яку перевіряємо, Assert — перевірка результату. Тест читається як коротка історія «дано → дія → результат», і одразу видно, що саме тестується. Якщо в тесті дві різні дії, його варто розділити.

**3. Як pytest знаходить тести і як записується перевірка.**
pytest шукає в `testpaths` (у нас `tests/`) файли `test_*.py`, у них функції `test_*` (і класи `Test*`). Перевірка — звичайний `assert`; якщо умова хибна, pytest показує обидва значення, які порівнювались.

**4. Що таке fixture і навіщо окрема тестова база.**
Fixture — функція з `@pytest.fixture`, яка готує потрібне тесту (застосунок, клієнт, товар); тест отримує її, вказавши ім'я в параметрах. Fixture можуть залежати одна від одної: `catalog` → `client` → `app`. Окрема база потрібна, щоб тести не псували робочі дані і завжди починали з відомого стану, інакше результат залежав би від того, що лежить у базі і в якому порядку запущено тести.

**5. Навіщо перевіряти помилкові сценарії.**
Користувачі (і зловмисники) надсилають некоректні дані частіше, ніж здається. Якщо не перевірити, що сервер відповідає 400 і нічого не записує, некоректні дані потраплять у базу або сервер впаде з 500. Наприклад, `price=True` у Python — це `1`, і без окремої перевірки воно пройшло б як ціна.

**6. Що показує покриття коду і чи означає 100 % відсутність помилок.**
Покриття — частка рядків (і розгалужень `if`), які виконались під час тестів. Воно показує, який код не перевірявся взагалі. 100 % не означає відсутності помилок: рядок може виконатись, але тест не перевіряє його результат, або може бракувати перевірки на певне значення.

**7. Чому unit тестів має бути більше.**
Unit тести швидкі (54 виконуються за частки секунди), не залежать від бази й мережі і точно вказують місце помилки. Integration тести повільніші й складніші, а E2E найповільніші (браузер). Тому основну масу перевірок (усі граничні значення) зроблено unit тестами, а integration тести перевіряють, що частини правильно з'єднані.
