import pytest

from app import create_app
from app.routes import reset_db

BASE = "/api/v1"
PRODUCT = {"name": "Ноутбук", "price": 74990.0, "category": "Электроника", "stock": 15}


@pytest.fixture
def client():
    reset_db()
    app = create_app(testing=True)
    return app.test_client()


@pytest.fixture
def auth(client):
    r = client.post(f"{BASE}/auth/login", json={"username": "admin", "password": "secret"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


# 1. Успешный логин и получение токена
def test_login_success(client):
    r = client.post(f"{BASE}/auth/login", json={"username": "admin", "password": "secret"})
    assert r.status_code == 200
    assert "access_token" in r.get_json()


def test_login_wrong_password(client):
    r = client.post(f"{BASE}/auth/login", json={"username": "admin", "password": "bad"})
    assert r.status_code == 401


# 2. Доступ к защищённому эндпоинту с валидным токеном
def test_protected_with_valid_token(client, auth):
    r = client.get(f"{BASE}/products", headers=auth)
    assert r.status_code == 200


# 3. Отказ в доступе без токена (401) и с мусорным токеном
def test_protected_without_token(client):
    assert client.get(f"{BASE}/products").status_code == 401


def test_protected_with_invalid_token(client):
    r = client.get(f"{BASE}/products", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


# 4. Создание сущности — 201
def test_create_product(client, auth):
    r = client.post(f"{BASE}/products", json=PRODUCT, headers=auth)
    assert r.status_code == 201
    body = r.get_json()
    assert body["id"] == 1 and body["name"] == PRODUCT["name"]


# 5. Получение списка
def test_list_products(client, auth):
    client.post(f"{BASE}/products", json=PRODUCT, headers=auth)
    client.post(f"{BASE}/products", json={**PRODUCT, "name": "Мышь"}, headers=auth)
    r = client.get(f"{BASE}/products", headers=auth)
    assert r.status_code == 200
    assert r.get_json()["total"] == 2
    assert len(r.get_json()["items"]) == 2


def test_get_product_by_id(client, auth):
    client.post(f"{BASE}/products", json=PRODUCT, headers=auth)
    r = client.get(f"{BASE}/products/1", headers=auth)
    assert r.status_code == 200
    assert r.get_json()["category"] == "Электроника"


# 6. Несуществующий ID — 404
@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_not_found(client, auth, method):
    kwargs = {"json": PRODUCT} if method == "put" else {}
    r = getattr(client, method)(f"{BASE}/products/999", headers=auth, **kwargs)
    assert r.status_code == 404


def test_update_product(client, auth):
    client.post(f"{BASE}/products", json=PRODUCT, headers=auth)
    new = {**PRODUCT, "price": 69990.0, "stock": 10}
    r = client.put(f"{BASE}/products/1", json=new, headers=auth)
    assert r.status_code == 200
    assert r.get_json()["price"] == 69990.0


def test_delete_product(client, auth):
    client.post(f"{BASE}/products", json=PRODUCT, headers=auth)
    assert client.delete(f"{BASE}/products/1", headers=auth).status_code == 204
    assert client.get(f"{BASE}/products/1", headers=auth).status_code == 404


@pytest.mark.parametrize("field,value", [
    ("price", 0), ("price", -5), ("stock", -1), ("name", ""), ("category", ""),
])
def test_validation_error_422(client, auth, field, value):
    r = client.post(f"{BASE}/products", json={**PRODUCT, field: value}, headers=auth)
    assert r.status_code == 422


def test_pagination_and_filter(client, auth):
    for i in range(5):
        cat = "Электроника" if i % 2 == 0 else "Книги"
        client.post(f"{BASE}/products", json={**PRODUCT, "name": f"T{i}", "category": cat}, headers=auth)
    r = client.get(f"{BASE}/products?skip=1&limit=2", headers=auth).get_json()
    assert r["total"] == 5 and len(r["items"]) == 2
    r = client.get(f"{BASE}/products?category=Книги", headers=auth).get_json()
    assert r["total"] == 2


def test_swagger_available(client):
    assert client.get("/apidocs/").status_code == 200
    spec = client.get("/apispec_1.json").get_json()
    assert "/api/v1/products" in spec["paths"]
    assert "/api/v1/auth/login" in spec["paths"]
    assert "Bearer" in spec["securityDefinitions"]
