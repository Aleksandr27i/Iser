"""
iser/database/schemas/ledger_schema.py — Схемы уровня базы данных (Database Schemas) для финансового реестра ISER.

Обеспечивает строгую валидацию, типизацию и сериализацию:
1. JSONB-структур служебных метаданных, антифрод-аудита и параметров транзакций.
2. Контрактов маппинга строк таблицы `ledger_entries` (SQLAlchemy 2.0 ORM <-> Repository Layer).
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionTypeEnum(str, Enum):
    """Классификация финансовых операций в реестре Ledger."""
    P2P_TRANSFER = "p2p_transfer"           # Перевод наличных между игроками
    BANK_DEPOSIT = "bank_deposit"           # Внесение наличных на банковский счет
    BANK_WITHDRAW = "bank_withdraw"         # Снятие наличных с банковского счета
    BANK_TRANSFER = "bank_transfer"         # Безналичный банковский перевод между игроками
    QUEST_REWARD = "quest_reward"           # Награда за выполнение квеста или контракта
    NPC_PURCHASE = "npc_purchase"           # Покупка предмета/услуги у NPC-торговца
    NPC_SALE = "npc_sale"                   # Продажа предмета NPC-торговцу
    SYSTEM_TAX = "system_tax"               # Списание системного налога или пошлины
    ADMIN_GRANT = "admin_grant"             # Административное начисление/списание средств
    CRAFT_FEE = "craft_fee"                 # Оплата стоимости крафта или ремонта


class LedgerMetadataJSONSchema(BaseModel):
    """
    Схема валидации JSONB-колонки `metadata` в таблице `ledger_entries`.
    Сохраняет детальный контекст проведения операции для системы AntiFraudService и аудита.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    client_ip: Optional[str] = Field(
        default=None,
        max_length=45,
        description="IP-адрес клиента при совершении транзакции через Mini App.",
    )
    client_platform: Optional[str] = Field(
        default=None,
        max_length=32,
        description="Платформа (telegram_bot, mini_app, web_api).",
    )
    anti_fraud_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Коэффициент риска транзакции, вычисленный AntiFraudService.",
    )
    tax_rate_applied: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Процент налоговой ставки или системной комиссии, удержанный при переводе.",
    )
    related_quest_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Идентификатор связанного квеста или события (если применимо).",
    )
    related_item_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Идентификатор предмета при торговых операциях.",
    )
    custom_notes: Dict[str, Any] = Field(
        default_factory=dict,
        description="Допроизвольные служебные теги и параметры операции.",
    )


class LedgerEntryPersistenceSchema(BaseModel):
    """
    Полная схема чтения записи финансового реестра из таблицы `ledger_entries` PostgreSQL.
    Используется репозиториями для аудита и выписки по счетам.
    """
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int = Field(..., gt=0, description="Уникальный суррогатный ID записи в реестре.")
    transaction_id: str = Field(..., min_length=1, max_length=64, description="Уникальный UUID транзакции (идемпотентность).")
    sender_character_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="ID персонажа-отправителя (None для системных начислений).",
    )
    receiver_character_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="ID персонажа-получателя (None для системных списаний/налогов).",
    )
    amount: int = Field(..., description="Сумма транзакции в игровой валюте (всегда положительная).")
    fee: int = Field(default=0, ge=0, description="Сумма удержанной комиссии системы.")
    balance_after: int = Field(..., ge=0, description="Баланс отправителя/инициатора сразу после завершения операции.")
    entry_type: TransactionTypeEnum = Field(..., description="Тип финансовой операции.")
    description: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Текстовое описание или назначение платежа.",
    )
    metadata_payload: LedgerMetadataJSONSchema = Field(
        default_factory=LedgerMetadataJSONSchema,
        description="Десериализованные служебные метаданные и антифрод-телеметрия из JSONB.",
    )
    created_at: datetime = Field(..., description="Точная временная метка проведения транзакции (UTC).")

    @field_validator("transaction_id", mode="before")
    @classmethod
    def sanitize_transaction_id(cls, value: str) -> str:
        """Очищает UUID от лишних символов."""
        return value.strip()


class LedgerEntryCreatePersistenceSchema(BaseModel):
    """
    Схема валидации данных перед созданием новой записи в таблице `ledger_entries`.
    """
    model_config = ConfigDict(extra="forbid")

    transaction_id: str = Field(..., min_length=1, max_length=64)
    sender_character_id: Optional[int] = Field(default=None, gt=0)
    receiver_character_id: Optional[int] = Field(default=None, gt=0)
    amount: int = Field(..., gt=0)
    fee: int = Field(default=0, ge=0)
    balance_after: int = Field(..., ge=0)
    entry_type: TransactionTypeEnum
    description: Optional[str] = Field(default=None, max_length=255)
    metadata_payload: LedgerMetadataJSONSchema = Field(default_factory=LedgerMetadataJSONSchema)

    def to_orm_dict(self) -> Dict[str, Any]:
        """Преобразует схему в словарь для передачи в ORM-модель LedgerEntryModel."""
        data = self.model_dump()
        data["entry_type"] = self.entry_type.value
        # Маппинг поля metadata_payload на колонку `metadata` в таблице
        data["metadata"] = self.metadata_payload.model_dump(mode="json")
        data.pop("metadata_payload", None)
        return data
        