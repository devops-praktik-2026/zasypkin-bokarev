"""Совместимое изменение: необязательное поле note к заказу.

Поле допускает NULL, поэтому старый код (который о нём не знает) продолжает
работать с новой структурой без изменений. Новая версия пишет в поле,
старая — нет; возврат старой версии не требует отмены миграции.

Revision ID: 0002_order_note
Revises: 0001_create_orders
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_order_note"
down_revision: str | None = "0001_create_orders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("note", sa.String(length=256), nullable=True))


def downgrade() -> None:
    # Обратная миграция теряет значения note: это описано в runbook,
    # обычный откат кода (переключение current) структуру не трогает.
    op.drop_column("orders", "note")
