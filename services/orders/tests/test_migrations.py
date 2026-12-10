"""Тесты совместимости миграций базы данных (карточка 4.4).

Главное свойство совместимого изменения: старый код продолжает работать
с новой структурой. Проверяем на SQLite: миграция 0002 добавляет
необязательное поле note, и после него запрос старого образца
(без note) выполняется так же, как до него.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

INI_PATH = Path(__file__).resolve().parents[1] / "orders" / "alembic.ini"


@pytest.fixture()
def database_url(tmp_path: Path) -> str:
    return f"sqlite:///{tmp_path / 'orders.db'}"


def make_config(database_url: str) -> Config:
    cfg = Config(str(INI_PATH))
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def columns(engine, table: str) -> dict:
    """Имя колонки -> допускает ли NULL (notnull == 0)."""
    with engine.connect() as conn:
        rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
    return {r[1]: r[3] == 0 for r in rows}


def insert_order_old_style(url: str) -> None:
    """Вставка, которую делает старый код: поля id/account_id/item/quantity."""
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO orders (account_id, item, quantity) VALUES (1, 'Кофемолка', 2)")
        )


def test_upgrade_head_creates_table_and_compatible_column(database_url):
    cfg = make_config(database_url)
    command.upgrade(cfg, "head")

    engine = create_engine(database_url)
    cols = columns(engine, "orders")
    assert "note" in cols and cols["note"], "поле note должно допускать NULL"


def test_old_code_works_before_and_after_compatible_migration(database_url):
    cfg = make_config(database_url)
    command.upgrade(cfg, "0001")
    insert_order_old_style(database_url)  # старый код на старой схеме

    command.upgrade(cfg, "0002")  # применяем совместимое изменение
    insert_order_old_style(database_url)  # старый код на новой схеме — без note

    command.downgrade(cfg, "0001")  # обратная миграция (учебная база)
    insert_order_old_style(database_url)  # и снова старая вставка

    engine = create_engine(database_url)
    with engine.connect() as conn:
        count = conn.execute(text("SELECT count(*) FROM orders")).scalar()
    assert count == 3


def test_orders_migrate_command(monkeypatch, tmp_path):
    """Команда orders-migrate создаёт структуру из настроек приложения."""
    from orders import config as orders_config
    from orders.db_migrate import main as orders_migrate

    url = f"sqlite:///{tmp_path / 'migrate.db'}"
    monkeypatch.setattr(orders_config.settings, "database_url", url)

    orders_migrate()

    from sqlalchemy import create_engine, inspect

    names = set(inspect(create_engine(url)).get_table_names())
    assert "orders" in names  # таблица создана миграцией
