"""CRUD-эндпоинты ресурса /api/v1/products (in-memory хранилище)."""
from flask import Blueprint, abort, jsonify, request
from flask_jwt_extended import jwt_required

from .models import Product, ProductIn

products_bp = Blueprint("products", __name__, url_prefix="/api/v1/products")

_db: dict[int, Product] = {}
_seq = {"next": 1}


def reset_db():
    """Очистка хранилища (используется в тестах)."""
    _db.clear()
    _seq["next"] = 1


def _int_arg(name, default, minimum, maximum=None):
    raw = request.args.get(name, default)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        abort(422, f"Параметр {name} должен быть целым числом")
    if value < minimum or (maximum is not None and value > maximum):
        abort(422, f"Параметр {name} вне допустимого диапазона")
    return value


def _get_or_404(product_id: int) -> Product:
    product = _db.get(product_id)
    if product is None:
        abort(404, f"Товар с id={product_id} не найден")
    return product


@products_bp.get("")
@jwt_required()
def list_products():
    """Список товаров (пагинация и фильтр по категории)
    ---
    tags:
      - Products
    summary: Список товаров
    security:
      - Bearer: []
    parameters:
      - {in: query, name: skip, type: integer, default: 0, description: Сколько записей пропустить}
      - {in: query, name: limit, type: integer, default: 10, description: Размер страницы (1-100)}
      - {in: query, name: category, type: string, description: Фильтр по категории}
    responses:
      200:
        description: Страница товаров
        schema:
          type: object
          properties:
            total: {type: integer}
            skip: {type: integer}
            limit: {type: integer}
            items:
              type: array
              items: {$ref: '#/definitions/Product'}
      401:
        description: Нет токена или он невалиден
    definitions:
      Product:
        type: object
        properties:
          id: {type: integer, example: 1}
          name: {type: string, example: Ноутбук}
          price: {type: number, example: 74990.0}
          category: {type: string, example: Электроника}
          stock: {type: integer, example: 15}
    """
    skip = _int_arg("skip", 0, 0)
    limit = _int_arg("limit", 10, 1, 100)
    items = list(_db.values())
    category = request.args.get("category")
    if category:
        items = [p for p in items if p.category.lower() == category.lower()]
    page = items[skip: skip + limit]
    return jsonify(total=len(items), skip=skip, limit=limit,
                   items=[p.model_dump() for p in page])


@products_bp.get("/<int:product_id>")
@jwt_required()
def get_product(product_id):
    """Получение товара по id
    ---
    tags:
      - Products
    summary: Товар по идентификатору
    security:
      - Bearer: []
    parameters:
      - {in: path, name: product_id, type: integer, required: true}
    responses:
      200:
        description: Товар
        schema: {$ref: '#/definitions/Product'}
      401:
        description: Не авторизован
      404:
        description: Товар не найден
    """
    return jsonify(_get_or_404(product_id).model_dump())


@products_bp.post("")
@jwt_required()
def create_product():
    """Создание товара
    ---
    tags:
      - Products
    summary: Создание товара
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [name, price, category, stock]
          properties:
            name: {type: string, example: Ноутбук}
            price: {type: number, example: 74990.0}
            category: {type: string, example: Электроника}
            stock: {type: integer, example: 15}
    responses:
      201:
        description: Товар создан
        schema: {$ref: '#/definitions/Product'}
      401:
        description: Не авторизован
      422:
        description: Ошибка валидации
    """
    data = ProductIn.model_validate(request.get_json(silent=True) or {})
    product = Product(id=_seq["next"], **data.model_dump())
    _db[product.id] = product
    _seq["next"] += 1
    return jsonify(product.model_dump()), 201


@products_bp.put("/<int:product_id>")
@jwt_required()
def update_product(product_id):
    """Полное обновление товара
    ---
    tags:
      - Products
    summary: Полное обновление товара
    security:
      - Bearer: []
    parameters:
      - {in: path, name: product_id, type: integer, required: true}
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [name, price, category, stock]
          properties:
            name: {type: string}
            price: {type: number}
            category: {type: string}
            stock: {type: integer}
    responses:
      200:
        description: Товар обновлён
        schema: {$ref: '#/definitions/Product'}
      401:
        description: Не авторизован
      404:
        description: Товар не найден
      422:
        description: Ошибка валидации
    """
    _get_or_404(product_id)
    data = ProductIn.model_validate(request.get_json(silent=True) or {})
    product = Product(id=product_id, **data.model_dump())
    _db[product_id] = product
    return jsonify(product.model_dump())


@products_bp.delete("/<int:product_id>")
@jwt_required()
def delete_product(product_id):
    """Удаление товара
    ---
    tags:
      - Products
    summary: Удаление товара
    security:
      - Bearer: []
    parameters:
      - {in: path, name: product_id, type: integer, required: true}
    responses:
      204:
        description: Товар удалён
      401:
        description: Не авторизован
      404:
        description: Товар не найден
    """
    _get_or_404(product_id)
    del _db[product_id]
    return "", 204
