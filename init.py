"""
core/__init__.py — Ядро игрового движка ISER (Game Core Engine).
Экспортирует фундаментальные компоненты архитектуры: результаты операций,
системные исключения, шину событий, управление игровым временем и контекст.
"""

from core.exceptions import (
    IserBaseException,
    GameLogicError,
    ValidationError,
    AuthorizationError,
    DatabaseError,
    InsufficientFundsError,
    CharacterNotFoundError,
    FeatureNotImplementedError,
)
from core.result import OperationResult
from core.context import ExecutionContext
from core.events import GameEvent, EventType
from core.event_bus import EventBus, global_event_bus
from core.game_time import GameCalendar, GameTimeManager
from core.clock import ServerClock
from core.identifiers import IDGenerator
from core.feature_flags import FeatureFlags
from core.service_registry import CoreServiceRegistry

__version__ = "1.0.0"

__all__ = [
    # Исключения
    "IserBaseException",
    "GameLogicError",
    "ValidationError",
    "AuthorizationError",
    "DatabaseError",
    "InsufficientFundsError",
    "CharacterNotFoundError",
    "FeatureNotImplementedError",
    
    # Результаты операций
    "OperationResult",
    
    # Контекст
    "ExecutionContext",
    
    # События и шина
    "GameEvent",
    "EventType",
    "EventBus",
    "global_event_bus",
    
    # Время и календарь
    "GameCalendar",
    "GameTimeManager",
    "ServerClock",
    
    # Утилиты и реестры
    "IDGenerator",
    "FeatureFlags",
    "CoreServiceRegistry",
]
