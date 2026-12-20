"""Pydantic-схемы сущности «Товар» с валидацией полей."""
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class ProductIn(BaseModel):
    """Тело запроса для создания/полного обновления."""
    name: str = Field(min_length=1, max_length=200, description="Наименование")
    price: float = Field(gt=0, description="Цена, строго больше 0")
    category: str = Field(min_length=1, max_length=100, description="Категория")
    stock: int = Field(ge=0, description="Остаток на складе, не меньше 0")


class Product(ProductIn):
    id: int
