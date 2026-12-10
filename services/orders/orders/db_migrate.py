"""Команда миграций приложения.

Вызывается сценарием настройки до переключения current:
    /opt/orders/releases/<версия>/venv/bin/orders-migrate

Адрес базы берётся из настроек (DATABASE_URL / файл .env в рабочем
каталоге приложения), как у самого приложения.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config

from orders.config import settings


def main() -> None:
    ini_path = Path(__file__).parent / "alembic.ini"
    cfg = Config(str(ini_path))
    # Ссылка на миграции внутри пакета; адрес базы — из настроек.
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(cfg, "head")
