"""JWT-логика: выдача токена и обработчики ошибок аутентификации."""
import os
from datetime import timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import JWTManager, create_access_token

from .models import LoginRequest

jwt = JWTManager()
auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")

# Для учебных целей — фиксированный пользователь
USERS = {"admin": "secret"}


def init_jwt(app):
    app.config["JWT_SECRET_KEY"] = os.getenv(
        "JWT_SECRET_KEY", "dev-secret-key-change-me-in-production-0123456789"
    )
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=30)
    jwt.init_app(app)


# Все ошибки токена -> 401 Unauthorized (по умолчанию библиотека отдаёт 422 для невалидного токена)
@jwt.unauthorized_loader
def _missing(reason):
    return jsonify({"detail": "Требуется токен: " + reason}), 401


@jwt.invalid_token_loader
def _invalid(reason):
    return jsonify({"detail": "Невалидный токен: " + reason}), 401


@jwt.expired_token_loader
def _expired(header, payload):
    return jsonify({"detail": "Срок действия токена истёк"}), 401


@auth_bp.post("/login")
def login():
    """Получение JWT по логину и паролю
    ---
    tags:
      - Auth
    summary: Получение JWT
    description: Принимает username и password, возвращает access_token (срок жизни 30 минут).
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [username, password]
          properties:
            username: {type: string, example: admin}
            password: {type: string, example: secret}
    responses:
      200:
        description: Токен выдан
        schema:
          type: object
          properties:
            access_token: {type: string}
            token_type: {type: string, example: bearer}
            expires_in: {type: integer, example: 1800}
      401:
        description: Неверный логин или пароль
      422:
        description: Ошибка валидации тела запроса
    """
    data = LoginRequest.model_validate(request.get_json(silent=True) or {})
    if USERS.get(data.username) != data.password:
        return jsonify({"detail": "Неверный логин или пароль"}), 401
    token = create_access_token(identity=data.username)
    return jsonify(access_token=token, token_type="bearer", expires_in=1800)
