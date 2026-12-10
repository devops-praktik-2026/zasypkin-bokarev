"""Подготовка окружения для миграций.

Миграция — записанное изменение структуры базы данных. Каждое изменение
лежит отдельным файлом в migrations/versions и применяется командой
`orders-migrate` (это тонкая обёртка над alembic upgrade head).
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from orders import models  # noqa: F401  нужен, чтобы таблицы попали в Base.metadata
from orders.config import settings
from orders.db import Base

config = context.config
# Адрес базы задан явно (тесты, команда миграции) — приоритет у него;
# иначе берём из настроек приложения (DATABASE_URL / .env рабочего каталога).
if not config.get_main_option("sqlalchemy.url"):
    config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        version_table="orders_alembic_version",
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with engine.connect() as connection:
        # render_as_batch нужен для ALTER TABLE в SQLite: SQLite не умеет
        # менять таблицу напрямую, alembic пересобирает её по частям.
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            version_table="orders_alembic_version",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
