"""
core/events.py — Система событий и типов событий игрового мира ISER.
Определяет перечисление всех возможных событий в игре (EventType) 
и структуру данных события (GameEvent) для межмодульного взаимодействия через EventBus.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import Dict, Any, Optional


class EventType(str, Enum):
    """
    Полный реестр типов событий (Event Types) в экосистеме ISER.
    Используется для фильтрации, подписки и диспетчеризации в EventBus.
    """
    
    # --- 1. Системные события и жизненный цикл ---
    SYSTEM_STARTUP = "system.startup"
    SYSTEM_SHUTDOWN = "system.shutdown"
    WORLD_TICK = "world.tick"
    YEAR_CHANGED = "world.year_changed"
    MONTH_CHANGED = "world.month_changed"
    
    # --- 2. События персонажа и жизни (Life Module) ---
    CHARACTER_CREATED = "character.created"
    CHARACTER_AGED_UP = "character.aged_up"
    CHARACTER_DIED = "character.died"
    CHARACTER_STATUS_CHANGED = "character.status_changed"
    
    # --- 3. Финансовые и экономические события (Economy & Bank) ---
    CURRENCY_ISSUED = "economy.currency_issued"
    CURRENCY_BURNED = "economy.currency_burned"
    MONEY_TRANSFERRED = "economy.money_transferred"
    BANK_ACCOUNT_OPENED = "bank.account_opened"
    BANK_DEPOSIT_CREATED = "bank.deposit_created"
    BANK_LOAN_ISSUED = "bank.loan_issued"
    
    # --- 4. Бизнес и коммерция (Business Module) ---
    BUSINESS_OPENED = "business.opened"
    BUSINESS_CLOSED = "business.closed"
    BUSINESS_PROFIT_ACCRUED = "business.profit_accrued"
    BUSINESS_OWNERSHIP_TRANSFERRED = "business.ownership_transferred"
    
    # --- 5. Административные события (Admin Module) ---
    ADMIN_RANK_CHANGED = "admin.rank_changed"
    ADMIN_ACTION_PERFORMED = "admin.action_performed"
    USER_BANNED = "admin.user_banned"
    USER_UNBANNED = "admin.user_unbanned"
    
    # --- 6. Социальные взаимодействия и имущество ---
    PROPERTY_ACQUIRED = "property.acquired"
    PROPERTY_SOLD = "property.sold"
    INVENTORY_ITEM_ADDED = "inventory.item_added"
    INVENTORY_ITEM_REMOVED = "inventory.item_removed"


@dataclass
class GameEvent:
    """
    Структура данных единичного игрового события.
    Передается через EventBus всем подписчикам данного типа события.
    """
    # Уникальный идентификатор события (UUIDv4)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Тип события из перечисления EventType
    event_type: EventType = EventType.WORLD_TICK
    
    # Временная метка возникновения события (UTC)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Telegram ID или идентификатор сущности, инициировавшей событие (Actor)
    actor_id: Optional[int] = None
    
    # Идентификатор целевой сущности (Target), если применимо
    target_id: Optional[int] = None
    
    # Произвольная полезная нагрузка с деталями события (Payload)
    payload: Dict[str, Any] = field(default_factory=dict)
    
    # Дополнительные системные метаданные (например, request_id, source module)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Сериализует объект события в словарь для логирования, сохранения в БД 
        или передачи в брокер сообщений (Redis).
        """
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "actor_id": self.actor_id,
            "target_id": self.target_id,
            "payload": self.payload,
            "metadata": self.metadata
        }

    @classmethod
    from_dict(cls, data: Dict[str, Any]) -> "GameEvent":
        """
        Восстанавливает объект GameEvent из словаря.
        """
        raw_timestamp = data.get("timestamp")
        timestamp = (
            datetime.fromisoformat(raw_timestamp)
            if raw_timestamp
            else datetime.now(timezone.utc)
        )

        return cls(
            event_id=data.get("event_id", str(uuid.uuid4())),
            event_type=EventType(data.get("event_type", EventType.WORLD_TICK)),
            timestamp=timestamp,
            actor_id=data.get("actor_id"),
            target_id=data.get("target_id"),
            payload=data.get("payload", {}),
            metadata=data.get("metadata", {})
        )
