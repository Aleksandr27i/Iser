"""
core/context.py — Контекст выполнения операций и запросов в проекте ISER.
Предоставляет асинхронное локальное хранилище контекста (ContextVar), 
содержащее информацию о пользователе, активном персонаже, административных правах 
и параметрах сеанса для трассировки и безопасности.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Dict, Any, ContextManager
from contextvars import ContextVar


@dataclass
frozen=True)
class ExecutionContext:
    """
    Неизменяемый объект контекста выполнения текущей операции.
    Передается через сервисный слой и доступен асинхронно в любой точке кода.
    """
    # Уникальный идентификатор запроса/транзакции для логирования (UUIDv4)
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Telegram ID пользователя, инициировавшего действие
    user_id: int = 0
    
    # Внутренний ID персонажа в базе данных (если персонаж создан и выбран)
    character_id: Optional[int] = None
    
    # Административный ранг пользователя в игре (от 0 до 12 согласно settings.py)
    admin_rank: int = 0
    
    # Языковая локаль пользователя (по умолчанию русский)
    locale: str = "ru"
    
    # Временная метка создания контекста (UTC)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Дополнительные метаданные запроса (например, source: "telegram_callback", "game_loop", "cli")
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_authenticated(self) -> bool:
        """Проверяет, зарегистрирован ли пользователь в системе."""
        return self.user_id > 0

    @property
    def has_character(self) -> bool:
        """Проверяет, привязан ли к контексту активный игровой персонаж."""
        return self.character_id is not None

    def has_admin_rights(self, required_rank: int = 1) -> bool:
        """
        Проверяет, обладает ли пользователь достаточным административным рангом.
        
        :param required_rank: Минимальный требуемый ранг (от 1 до 12).
        :return: True, если ранг пользователя равен или выше требуемого.
        """
        return self.admin_rank >= required_rank


# Глобальная переменная контекста для асинхронного выполнения (Task-Local Storage)
_current_execution_context: ContextVar[Optional[ExecutionContext]] = ContextVar(
    "current_execution_context", default=None
)


class ExecutionContextManager:
    """
    Менеджер для управления жизненным циклом контекста выполнения 
    в асинхронных задачах и хендлерах.
    """

    @staticmethod
    def get_current() -> ExecutionContext:
        """
        Возвращает текущий контекст выполнения. 
        Если контекст не задан, возвращает пустой (анонимный) контекст по умолчанию.
        
        :return: Объект ExecutionContext.
        """
        context = _current_execution_context.get()
        if context is None:
            # Возвращаем дефолтный анонимный контекст, если он еще не был инициализирован
            return ExecutionContext()
        return context

    @staticmethod
    def set_current(context: ExecutionContext) -> Any:
        """
        Устанавливает текущий контекст выполнения для текущей асинхронной задачи.
        
        :param context: Экземпляр ExecutionContext.
        кенкен токен для сброса (Token), используемый в контекстном менеджере.
        """
        return _current_execution_context.set(context)

    @staticmethod
    def reset(token: Any) -> None:
        """Сбрасывает контекст по токену."""
        _current_execution_context.reset(token)


class execution_context_scope:
    """
    Асинхронный контекстный менеджер для временной установки контекста выполнения.
    Полезен в мидлварях, хендлерах Telegram и фоновыхоркестраторах.
    
    Пример использования:
        async with execution_context_scope(ExecutionContext(user_id=123, admin_rank=5)):
            # здесь доступен правильный контекст
            ctx = ExecutionContextManager.get_current()
    """

    def __init__(self, context: ExecutionContext) -> None:
        self.context = context
        self._token: Optional[Any] = None

    async def __aenter__(self) -> ExecutionContext:
        self._token = ExecutionContextManager.set_current(self.context)
        return self.context

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._token is not None:
            ExecutionContextManager.reset(self._token)

    def __enter__(self) -> ExecutionContext:
        self._token = ExecutionContextManager.set_current(self.context)
        return self.context

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._token is not None:
            ExecutionContextManager.reset(self._token)
            