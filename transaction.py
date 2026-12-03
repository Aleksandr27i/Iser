"""
infrastructure/database/transaction.py — ORM-модель финансовых транзакций проекта ISER.
Реализует финансовый реестр (Ledger) для учета всех движений средств в Iser Coin (IC) 
между игроками, бизнесами, банками и системными счетами.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Numeric, DateTime, Index, JSON, BigInteger, Enum as SQLEnum
import enum

from infrastructure.database.base import Base, TimestampMixin
from infrastructure.database.types import GUID, UTCDateTime


class TransactionType(str, enum.Enum):
    """Типы финансовых транзакций в мире ISER."""
    TRANSFER = "transfer"                 # Перевод между игроками
    SYSTEM_REWARD = "system_reward"       # Системная награда / зарплата
    BUSINESS_INCOME = "business_income"   # Доход от бизнеса
    CRIME_PAYOUT = "crime_payout"         # Выплата за криминальную активность / грабеж
    BANK_DEPOSIT = "bank_deposit"         # Пополнение банковского счета / вклад
    BANK_WITHDRAW = "bank_withdraw"       # Снятие со счета / выплата процентов
    TAX_PAYMENT = "tax_payment"           # Уплата налогов в казну
    MARKET_PURCHASE = "market_purchase"   # Покупка на игровом рынке
    ADMIN_ADJUSTMENT = "admin_adjustment" # Административная корректировка баланса


class TransactionStatus(str, enum.Enum):
    """Статусы выполнения транзакции."""
    PENDING = "pending"       # В обработке
    COMPLETED = "completed"   # Успешно выполнена
    FAILED = "failed"         # Ошибка выполнения
    CANCELLED = "cancelled"   # Отменена


class TransactionModel(Base, TimestampMixin):
    """
    ORM-модель таблицы транзакций (финансовый реестр ISER).
    Хранит неизменяемую историю всех финансовых операций.
    """
    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        primary_key=True,
        default=uuid.uuid4,
        comment="Уникальный идентификатор транзакции (UUID)"
    )

    reference: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
        comment="Человекочитаемый референс транзакции (например, TX_A1B2C3D4)"
    )

    sender_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        index=True,
        nullable=True,
        comment="Telegram ID отправителя (null для системных начислений)"
    )

    receiver_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        index=True,
        nullable=True,
        comment="Telegram ID получателя (null для системных списаний)"
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=18, scale=2),
        nullable=False,
        comment="Сумма транзакции в Iser Coin (IC)"
    )

    currency: Mapped[str] = mapped_column(
        String(16),
        default="IC",
        nullable=False,
        comment="Валюта транзакции (по умолчанию IC — Iser Coin)"
    )

    transaction_type: Mapped[str] = mapped_column(
        SQLEnum(TransactionType, name="transaction_type_enum", create_type=True),
        nullable=False,
        index=True,
        comment="Тип финансовой операции"
    )

    status: Mapped[str] = mapped_column(
        SQLEnum(TransactionStatus, name="transaction_status_enum", create_type=True),
        default=TransactionStatus.PENDING,
        nullable=False,
        index=True,
        comment="Статус выполнения транзакции"
    )

    description: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Текстовое описание или назначение платежа"
    )

    extra_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Дополнительные метаданные транзакции (комиссии, ID бизнеса, контекст)"
    )

    # Индексы для быстрого поиска транзакций по участникам
    __table_args__ = (
        Index("ix_transactions_sender_created", "sender_id", "created_at"),
        Index("ix_transactions_receiver_created", "receiver_id", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<TransactionModel(reference='{self.reference}', "
            f"type='{self.transaction_type}', amount={self.amount} {self.currency}, "
            f"status='{self.status}')>"
        )
        