"""initial_schema

Revision ID: 0001_initial
Revises: None
Create Date: 2026-10-10 00:00:00.000000

Проект: ISER (Telegram MMORPG)
Описание: Первая миграция схемы базы данных. Создает таблицы пользователей, персонажей и финансового реестра (Ledger).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Идентификаторы ревизий
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Применение миграции: создание начальных таблиц и индексов в PostgreSQL.
    """
    # 1. Создание таблицы пользователей (Telegram-аккаунты)
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="Уникальный внутренний ID пользователя"),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False, comment="Telegram User ID"),
        sa.Column("username", sa.String(length=64), nullable=True, comment="Юзернейм в Telegram (@username)"),
        sa.Column("language_code", sa.String(length=8), server_default="ru", nullable=False, comment="Языковая локаль (ru/en)"),
        sa.Column("is_blocked", sa.Boolean(), server_default=sa.text("false"), nullable=False, comment="Флаг блокировки бота"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="Дата регистрации"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="Дата обновления профиля"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("telegram_id", name=op.f("uq_users_telegram_id")),
    )
    op.create_index(op.f("ix_users_telegram_id"), "users", ["telegram_id"], unique=False)

    # 2. Создание таблицы персонажей (Core MMORPG Entity)
    op.create_table(
        "characters",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="Уникальный ID персонажа"),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="ID владельца (внешний ключ на users.id)"),
        sa.Column("name", sa.String(length=32), nullable=False, comment="Имя персонажа в игре"),
        sa.Column("life_path", sa.String(length=32), nullable=False, comment="Жизненный путь / класс (например, сорвиголова, ученый и т.д.)"),
        sa.Column("level", sa.Integer(), server_default="1", nullable=False, comment="Текущий уровень персонажа"),
        sa.Column("experience", sa.BigInteger(), server_default="0", nullable=False, comment="Накопленный опыт (XP)"),
        
        # Здоровье и статус
        sa.Column("health", sa.Integer(), server_default="100", nullable=False, comment="Текущее здоровье"),
        sa.Column("max_health", sa.Integer(), server_default="100", nullable=False, comment="Максимальное здоровье"),
        sa.Column("stamina", sa.Integer(), server_default="100", nullable=False, comment="Текущая выносливость"),
        sa.Column("max_stamina", sa.Integer(), server_default="100", nullable=False, comment="Максимальная выносливость"),
        sa.Column("health_status", sa.String(length=32), server_default="healthy", nullable=False, comment="Статус здоровья (здоров, ранен, мертв)"),
        sa.Column("is_alive", sa.Boolean(), server_default=sa.text("true"), nullable=False, comment="Флаг жизни персонажа"),
        
        # Экономика (Value Objects: Cash / Bank)
        sa.Column("cash", sa.BigInteger(), server_default="0", nullable=False, comment="Наличные деньги на руках"),
        sa.Column("bank", sa.BigInteger(), server_default="0", nullable=False, comment="Денежные средства на банковском счете"),
        
        # Координаты в игровом мире
        sa.Column("coord_x", sa.Integer(), server_default="0", nullable=False, comment="Координата X на карте"),
        sa.Column("coord_y", sa.Integer(), server_default="0", nullable=False, comment="Координата Y на карте"),
        sa.Column("zone_id", sa.String(length=64), server_default="starter_hub", nullable=False, comment="Идентификатор текущей игровой зоны"),
        
        # Системные поля дат
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="Дата создания персонажа"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="Дата последнего сохранения"),
        
        # Ограничения и внешние ключи
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_characters_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_characters")),
        sa.UniqueConstraint("name", name=op.f("uq_characters_name")),
    )
    op.create_index(op.f("ix_characters_user_id"), "characters", ["user_id"], unique=False)
    op.create_index(op.f("ix_characters_level"), "characters", ["level"], unique=False)

    # 3. Создание таблицы финансового реестра (Ledger) для аудита транзакций
    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="ID записи в реестре"),
        sa.Column("transaction_id", sa.String(length=64), nullable=False, comment="Уникальный UUID транзакции"),
        sa.Column("sender_character_id", sa.BigInteger(), nullable=True, comment="ID отправителя (если применимо)"),
        sa.Column("receiver_character_id", sa.BigInteger(), nullable=True, comment="ID получателя (если применимо)"),
        sa.Column("amount", sa.BigInteger(), nullable=False, comment="Сумма транзакции"),
        sa.Column("fee", sa.BigInteger(), server_default="0", nullable=False, comment="Комиссия системы"),
        sa.Column("balance_after", sa.BigInteger(), nullable=False, comment="Баланс после совершения операции"),
        sa.Column("entry_type", sa.String(length=32), nullable=False, comment="Тип операции (transfer, deposit, withdraw, reward, tax)"),
        sa.Column("description", sa.String(length=255), nullable=True, comment="Описание или комментарий к транзакции"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="Время проведения транзакции"),
        
        sa.ForeignKeyConstraint(["sender_character_id"], ["characters.id"], name=op.f("fk_ledger_entries_sender_character_id_characters"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["receiver_character_id"], ["characters.id"], name=op.f("fk_ledger_entries_receiver_character_id_characters"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ledger_entries")),
        sa.UniqueConstraint("transaction_id", name=op.f("uq_ledger_entries_transaction_id")),
    )
    op.create_index(op.f("ix_ledger_entries_transaction_id"), "ledger_entries", ["transaction_id"], unique=True)
    op.create_index(op.f("ix_ledger_entries_sender_character_id"), "ledger_entries", ["sender_character_id"], unique=False)
    op.create_index(op.f("ix_ledger_entries_receiver_character_id"), "ledger_entries", ["receiver_character_id"], unique=False)


def downgrade() -> None:
    """
    Откат миграции: удаление таблиц в порядке, обратном их созданию (для соблюдения внешних ключей).
    """
    op.drop_index(op.f("ix_ledger_entries_receiver_character_id"), table_name="ledger_entries")
    op.drop_index(op.f("ix_ledger_entries_sender_character_id"), table_name="ledger_entries")
    op.drop_index(op.f("ix_ledger_entries_transaction_id"), table_name="ledger_entries")
    op.drop_table("ledger_entries")

    op.drop_index(op.f("ix_characters_level"), table_name="characters")
    op.drop_index(op.f("ix_characters_user_id"), table_name="characters")
    op.drop_table("characters")

    op.drop_index(op.f("ix_users_telegram_id"), table_name="users")
    op.drop_table("users")
    