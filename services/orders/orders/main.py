"""Точка входа сервиса заказов.

Запуск вручную:
    uvicorn orders.main:app --reload --port 8002
"""

from importlib.metadata import version as package_version

from fastapi import FastAPI
from pydantic import BaseModel

from orders.api import router
from orders.config import settings
from orders.db import Base, engine

app = FastAPI(
    title="Сервис заказов",
    description="Принимает заказы и хранит их историю покупок.",
    version=package_version("orders"),
)

app.include_router(router)

# Структура базы создаётся при старте до карточки 4.4; миграции заменят это.
Base.metadata.create_all(bind=engine)


class HealthRead(BaseModel):
    status: str
    service: str
    version: str


@app.get("/health", response_model=HealthRead, tags=["Служебное"], summary="Жив ли сервис")
def health() -> HealthRead:
    return HealthRead(status="ok", service=settings.service_name, version=package_version("orders"))
