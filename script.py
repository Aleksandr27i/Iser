<%!
import re
%>\
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

Проект: ISER (Telegram MMORPG)
Описание: Автоматически сгенерированная миграция схемы базы данных PostgreSQL через SQLAlchemy 2.0 / Alembic.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# Идентификаторы ревизий для выстраивания цепочки миграций в Alembic
revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    """
    Применение миграции (обновление схемы базы данных до текущей версии).
    Выполняет создание таблиц, добавление колонок, индексов или ограничений.
    """
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """
    Откат миграции (возврат схемы базы данных к предыдущей версии).
    Выполняет удаление созданных в upgrade() таблиц, колонок и индексов в обратном порядке.
    """
    ${downgrades if downgrades else "pass"}
    