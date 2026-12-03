"""
infrastructure/database/types.py — Кастомные типы данных SQLAlchemy 2.0 для проекта ISER.
Содержит специализированные типы колонок для PostgreSQL (нативный GUID, 
гарантированный UTCDateTime для корректного учета времени и возраста персонажей).
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy.types import TypeDecorator, CHAR, DateTime
from sqlalchemy.dialects.postgresql import UUID as PG_UUID


class GUID(TypeDecorator):
    """
    Платформо-независимый тип UUID для SQLAlchemy.
    В PostgreSQL использует нативный высокопроизводительный тип UUID, 
    для других СБД (например, SQLite в тестах) автоматически падает до CHAR(36).
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value: Any, dialect: Any) -> Optional[Any]:
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value if dialect.name == "postgresql" else str(value)
        try:
            val_uuid = uuid.UUID(str(value))
            return val_uuid if dialect.name == "postgresql" else str(val_uuid)
        except (ValueError, TypeError):
            return value

    def process_result_value(self, value: Any, dialect: Any) -> Optional[uuid.UUID]:
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        try:
            return uuid.UUID(str(value))
        except (ValueError, TypeError):
            return value


class UTCDateTime(TypeDecorator):
    """
    Тип данных для колонок datetime с гарантированной поддержкой часового пояса UTC.
    Конвертирует все сохраняемые и извлекаемые из базы данных значения в aware datetime (UTC),
    что критически важно для расчета игрового времени, возраста персонажей и таймеров банов.
    """
    impl = DateTime
    cache_ok = True

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)

    def process_bind_param(self, value: Any, dialect: Any) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            if value.tzinfo is None:
                # Если передан наивный datetime, принудительно устанавливаем UTC
                return value.replace(tzinfo=timezone.utc)
            # Конвертируем в UTC
            return value.astimezone(timezone.utc)
        return value

    def process_result_value(self, value: Any, dialect: Any) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        return value
        