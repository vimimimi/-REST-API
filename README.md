# Практическое занятие № 7. Разработка REST API

**Дальневосточный федеральный университет**, Школа экономики и менеджмента, Департамент управления на основе данных

| | |
|---|---|
| **Дисциплина** | Проектирование и разработка бизнес-ориентированного программного обеспечения |
| **Направление** | 38.03.05 Бизнес-информатика, образовательная программа Бизнес-аналитика |
| **Тема** | Разработка REST API |
| **Вариант** | 3 — сущность «Товар / услуга» (Product), стек Б — Flask |
| **Студент** | Ильина Валерия Максимовна, группа Б1123-38.03.05ба |
| **Руководитель** | _______________ |

г. Владивосток, 2026

---

## Содержание

1. [Цель работы](#1-цель-работы)
2. [Бизнес-сущность и обоснование полей](#2-бизнес-сущность-и-обоснование-полей)
3. [Контракт API](#3-контракт-api)
4. [Структура проекта и запуск](#4-структура-проекта-и-запуск)
5. [Фрагменты кода](#5-фрагменты-кода)
6. [Документация Swagger UI и скриншоты](#6-документация-swagger-ui-и-скриншоты)
7. [Тестирование](#7-тестирование)
8. [Вывод](#8-вывод)

## 1. Цель работы

Сформировать практические навыки проектирования и разработки RESTful API для бизнес-приложения на Flask: спроектировать эндпоинты, реализовать аутентификацию на основе JWT, подключить документацию OpenAPI/Swagger и покрыть API автоматическими тестами на pytest.

В работе использован стек варианта Б: Flask, Flask-JWT-Extended, flasgger, pytest. Для валидации данных применена библиотека Pydantic, данные хранятся в памяти приложения (in-memory).

## 2. Бизнес-сущность и обоснование полей

Выбрана сущность **«Товар» (Product)**: запись каталога товаров и услуг компании. Она нужна для учёта ассортимента, ценообразования и складских остатков, поэтому набор полей отражает то, что бизнесу необходимо знать о позиции каталога:

- `id` (целое число) — уникальный идентификатор ресурса, используется в URL `/products/{id}`; назначается сервером, клиент задать его не может;
- `name` (строка, 1–200 символов) — наименование, основной идентифицирующий атрибут для пользователя;
- `price` (число, строго больше 0) — цена; нулевая или отрицательная цена не имеет бизнес-смысла;
- `category` (строка, 1–100 символов) — категория для группировки каталога и фильтрации (`?category=`);
- `stock` (целое число, не меньше 0) — остаток на складе; значение 0 означает, что товара нет в наличии, отрицательный остаток невозможен.

Для запросов создания и обновления используется схема `ProductIn` (без `id`), для ответов — схема `Product` (с `id`).

## 3. Контракт API

Все эндпоинты версионируются префиксом `/api/v1`. Контракт API приведён в таблице ниже: для каждого метода указаны путь, назначение и необходимость аутентификации.

| Метод | Путь | Назначение | Аутентификация |
|---|---|---|---|
| POST | `/api/v1/auth/login` | Получение JWT по логину и паролю | Нет |
| GET | `/api/v1/products` | Список товаров (`skip`, `limit`, `category`) | Да |
| GET | `/api/v1/products/{id}` | Товар по идентификатору | Да |
| POST | `/api/v1/products` | Создание товара (код 201) | Да |
| PUT | `/api/v1/products/{id}` | Полное обновление товара | Да |
| DELETE | `/api/v1/products/{id}` | Удаление товара (код 204) | Да |

Как видно из таблицы, открытым является только эндпоинт получения токена, все операции над ресурсом защищены. Ошибки возвращаются в едином формате `{"detail": ...}` с кодами: `401` — токен отсутствует, невалиден или просрочен, либо неверны логин и пароль; `404` — товар не найден; `422` — ошибка валидации данных или параметров запроса.

## 4. Структура проекта и запуск

```
.
├── app/
│   ├── __init__.py     # фабрика приложения, настройка Swagger, обработчики ошибок
│   ├── main.py         # точка входа
│   ├── models.py       # Pydantic-схемы
│   ├── auth.py         # JWT-логика
│   └── routes.py       # CRUD-эндпоинты
├── tests/
│   └── test_api.py     # тесты pytest
├── docs/screenshots/   # скриншоты Swagger UI
├── pytest.ini
└── requirements.txt
```

Запуск приложения и тестов:

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

flask --app app.main run          # Swagger UI: http://127.0.0.1:5000/apidocs/
pytest -v --cov=app               # тесты и покрытие
```

Для входа используется учебная пара `admin` / `secret`. Секретный ключ JWT можно задать переменной окружения `JWT_SECRET_KEY`.

## 5. Фрагменты кода

### 5.1. Модели данных (`app/models.py`)

Валидация полей описана декларативно через Pydantic: ограничения `gt=0` и `ge=0` гарантируют, что цена положительна, а остаток неотрицателен.

```python
class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    price: float = Field(gt=0)
    category: str = Field(min_length=1, max_length=100)
    stock: int = Field(ge=0)


class Product(ProductIn):
    id: int
```

### 5.2. JWT-аутентификация (`app/auth.py`)

Эндпоинт входа проверяет пару логин/пароль и выдаёт токен со сроком жизни 30 минут. По умолчанию Flask-JWT-Extended возвращает код 422 для невалидного токена, поэтому обработчики ошибок переопределены так, чтобы любая проблема с токеном давала 401.

```python
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=30)
USERS = {"admin": "secret"}                       # учебная пара логин/пароль

@auth_bp.post("/login")
def login():
    data = LoginRequest.model_validate(request.get_json(silent=True) or {})
    if USERS.get(data.username) != data.password:
        return jsonify({"detail": "Неверный логин или пароль"}), 401
    token = create_access_token(identity=data.username)
    return jsonify(access_token=token, token_type="bearer", expires_in=1800)

@jwt.unauthorized_loader
def _missing(reason):
    return jsonify({"detail": "Требуется токен: " + reason}), 401

@jwt.invalid_token_loader
def _invalid(reason):
    return jsonify({"detail": "Невалидный токен: " + reason}), 401

@jwt.expired_token_loader
def _expired(header, payload):
    return jsonify({"detail": "Срок действия токена истёк"}), 401
```

### 5.3. Маршруты (`app/routes.py`)

Каждый маршрут защищён декоратором `@jwt_required()`, который проверяет подпись и срок действия токена из заголовка `Authorization: Bearer <token>`. Отсутствующий товар обрабатывается через `abort(404)`.

```python
@products_bp.post("")
@jwt_required()
def create_product():
    data = ProductIn.model_validate(request.get_json(silent=True) or {})
    product = Product(id=_seq["next"], **data.model_dump())
    _db[product.id] = product
    _seq["next"] += 1
    return jsonify(product.model_dump()), 201


@products_bp.get("/<int:product_id>")
@jwt_required()
def get_product(product_id):
    return jsonify(_get_or_404(product_id).model_dump())


@products_bp.delete("/<int:product_id>")
@jwt_required()
def delete_product(product_id):
    _get_or_404(product_id)
    del _db[product_id]
    return "", 204
```

Ошибки валидации Pydantic (`ValidationError`) и стандартные HTTP-исключения преобразуются в JSON единым обработчиком в `create_app()`.

## 6. Документация Swagger UI и скриншоты

Документация генерируется библиотекой flasgger из docstring эндпоинтов в формате OpenAPI (Swagger 2.0). Интерфейс доступен по адресу `/apidocs/`, спецификация — по адресу `/apispec_1.json`. Схема авторизации `Bearer` описана в шаблоне спецификации, поэтому в интерфейсе работает кнопка **Authorize**. Все скриншоты сделаны при реальном запуске приложения.

### 6.1. Общий вид документации

![Swagger UI: список эндпоинтов](docs/screenshots/01_swagger_overview.png)

*Рисунок 1 – Главная страница Swagger UI.* На странице отображаются заголовок и версия API, описание, кнопка Authorize и два раздела: Auth с эндпоинтом входа и Products с пятью эндпоинтами CRUD. Замок рядом с методом показывает, что эндпоинт требует токен. Внизу в разделе Models описана схема `Product`.

### 6.2. Получение токена

![POST /auth/login: успешный вход](docs/screenshots/02_login_200.png)

*Рисунок 2 – Запрос `POST /api/v1/auth/login`.* В теле запроса переданы `username` и `password`, сервер вернул код 200 и JWT в поле `access_token`, срок жизни 1800 секунд (30 минут). Ниже Swagger показывает эквивалентную команду curl и описание возможных кодов ответа (200, 401, 422).

### 6.3. Отказ в доступе без токена

![GET /products без токена: 401](docs/screenshots/03_401_without_token.png)

*Рисунок 3 – Запрос `GET /api/v1/products` до авторизации.* В запросе нет заголовка `Authorization`, поэтому сервер отклонил его кодом 401 с пояснением в поле `detail`. Это подтверждает, что защищённые эндпоинты недоступны анонимным клиентам.

### 6.4. Авторизация в Swagger UI

![Окно Authorize](docs/screenshots/04_authorize.png)

*Рисунок 4 – Окно Available authorizations.* Токен введён в формате `Bearer <токен>` в схему `Bearer (apiKey)`, передаваемую в заголовке `Authorization`. Статус Authorized означает, что Swagger UI будет автоматически добавлять токен ко всем последующим запросам; само значение скрыто символами `******`.

### 6.5. Создание товара

![POST /products: 201](docs/screenshots/05_create_201.png)

*Рисунок 5 – Запрос `POST /api/v1/products`.* В теле передан новый товар «Ноутбук». Сервер вернул код 201 Created и созданный объект с присвоенным идентификатором `id`. В curl-команде виден заголовок `Authorization: Bearer ...`, добавленный после авторизации.

### 6.6. Список товаров с пагинацией

![GET /products: 200](docs/screenshots/06_list_200.png)

*Рисунок 6 – Запрос `GET /api/v1/products`.* Параметры `skip=0` и `limit=10` задают страницу, параметр `category` не использован. В ответе с кодом 200 приходят три товара в массиве `items` и служебные поля `total`, `skip`, `limit`, по которым клиент может организовать постраничный вывод.

### 6.7. Обработка несуществующего идентификатора

![GET /products/999: 404](docs/screenshots/07_get_404.png)

*Рисунок 7 – Запрос `GET /api/v1/products/999`.* Товара с таким идентификатором нет, и сервер вернул код 404 с сообщением «Товар с id=999 не найден». Так API сообщает об отсутствии ресурса, не раскрывая лишних деталей.

### 6.8. Валидация входных данных

![POST /products: 422](docs/screenshots/08_validation_422.png)

*Рисунок 8 – Попытка создать товар с отрицательной ценой.* В теле запроса `price = -5`, что нарушает ограничение `gt=0`. Сервер вернул код 422 и описание ошибки в поле `detail` с указанием проблемного поля, товар при этом не создан.

## 7. Тестирование

Для API написано 20 тестов pytest (по заданию требовалось не менее шести). Тесты используют `app.test_client()` и фикстуры: `client` создаёт приложение с чистым хранилищем, `auth` выполняет вход и возвращает заголовок с токеном. Тесты охватывают сценарии из задания: успешный логин, доступ с валидным токеном, отказ без токена (401), создание с кодом 201, получение списка и обработку несуществующего идентификатора (404). Дополнительно проверены неверный пароль, невалидный токен, обновление, удаление, пять случаев ошибок валидации (422), пагинация с фильтром и доступность Swagger.

Результат запуска `pytest -v --cov=app`:

```
tests/test_api.py::test_login_success PASSED                             [  5%]
tests/test_api.py::test_login_wrong_password PASSED                      [ 10%]
tests/test_api.py::test_protected_with_valid_token PASSED                [ 15%]
tests/test_api.py::test_protected_without_token PASSED                   [ 20%]
tests/test_api.py::test_protected_with_invalid_token PASSED              [ 25%]
tests/test_api.py::test_create_product PASSED                            [ 30%]
tests/test_api.py::test_list_products PASSED                             [ 35%]
tests/test_api.py::test_get_product_by_id PASSED                         [ 40%]
tests/test_api.py::test_not_found[get] PASSED                            [ 45%]
tests/test_api.py::test_not_found[put] PASSED                            [ 50%]
tests/test_api.py::test_not_found[delete] PASSED                         [ 55%]
tests/test_api.py::test_update_product PASSED                            [ 60%]
tests/test_api.py::test_delete_product PASSED                            [ 65%]
tests/test_api.py::test_validation_error_422[price-0] PASSED             [ 70%]
tests/test_api.py::test_validation_error_422[price--5] PASSED            [ 75%]
tests/test_api.py::test_validation_error_422[stock--1] PASSED            [ 80%]
tests/test_api.py::test_validation_error_422[name-] PASSED               [ 85%]
tests/test_api.py::test_validation_error_422[category-] PASSED           [ 90%]
tests/test_api.py::test_pagination_and_filter PASSED                     [ 95%]
tests/test_api.py::test_swagger_available PASSED                         [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.3-final-0 ________________

Name              Stmts   Miss  Cover   Missing
-----------------------------------------------
app/__init__.py      24      0   100%
app/auth.py          28      1    96%   38
app/main.py           4      4     0%   2-7
app/models.py        11      0   100%
app/routes.py        60      3    95%   23-24, 26
-----------------------------------------------
TOTAL               127      8    94%
============================== 20 passed in 1.02s ==============================
```

Все 20 тестов пройдены, общее покрытие кода составило 94 %. Непокрытыми остались запуск сервера в `main.py`, обработчик просроченного токена и ветки обработки некорректных значений `skip` и `limit`.

## 8. Вывод

Реализованный API соответствует принципам REST. Сущность «Товар» представлена ресурсом `/api/v1/products` с идентификатором в URL, а действия выражены HTTP-методами GET, POST, PUT и DELETE, а не глаголами в путях. Сервер не хранит сессий: каждый запрос содержит JWT в заголовке `Authorization`, то есть соблюдён принцип stateless. Интерфейс единообразен: JSON-формат, предсказуемые коды ответов (200, 201, 204, 401, 404, 422) и общий формат ошибок. Спецификация OpenAPI публикуется автоматически, а Swagger UI позволяет проверить работу всех эндпоинтов без отдельного клиента, как показано на скриншотах. Версионирование `/api/v1` даёт возможность развивать API без поломки существующих клиентов.

В результате выполнены все пять CRUD-операций, JWT-аутентификация со сроком жизни токена 30 минут, документация Swagger с рабочей кнопкой Authorize и автоматические тесты. Из дополнительных заданий реализованы пагинация (`?skip=&limit=`) и фильтрация по категории (`?category=`).
