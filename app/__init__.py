from flask import Flask, jsonify
from flasgger import Swagger
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException
import json

from .auth import init_jwt, auth_bp
from .routes import products_bp

SWAGGER_TEMPLATE = {
    "swagger": "2.0",
    "info": {
        "title": "Business API — Каталог товаров",
        "description": "Учебный REST API для сущности «Товар» (Flask + JWT). "
                       "Для доступа к защищённым методам: выполните POST /auth/login, "
                       "нажмите Authorize и введите: Bearer <access_token>.",
        "version": "1.0.0",
    },
    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "Введите токен в формате: Bearer {access_token}",
        }
    },
    "basePath": "/",
}


def create_app(testing: bool = False) -> Flask:
    app = Flask(__name__)
    app.config["JSON_AS_ASCII"] = False
    app.json.ensure_ascii = False
    app.config["TESTING"] = testing

    init_jwt(app)
    Swagger(app, template=SWAGGER_TEMPLATE)

    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)

    @app.errorhandler(ValidationError)
    def handle_validation(e: ValidationError):
        return jsonify({"detail": json.loads(e.json(include_url=False, include_context=False))}), 422

    @app.errorhandler(HTTPException)
    def handle_http(e: HTTPException):
        return jsonify({"detail": e.description}), e.code

    return app
