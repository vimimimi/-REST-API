"""Точка входа. Запуск: flask --app app.main run   (или python -m app.main)"""
from . import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
