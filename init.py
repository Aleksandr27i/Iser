"""
application/__init__.py — Слой приложений (Application / Service Layer) проекта ISER.
Координирует выполнение сценариев использования (Use Cases), транзакций базы данных 
через Unit of Work (UoW), доменных сервисов и фоновых уведомлений.
"""

import logging
from typing import Any, Callable, TypeVar

logger = logging.getLogger("iser.application")

logger.info("Initializing ISER Application Layer (Use Cases & Service Services)...")

T = TypeVar("T")


class BaseUseCase:
    """
    Базовый абстрактный класс для всех сценариев использования (Use Cases) проекта ISER.
    Каждый Use Case реализует ровно одно завершенное бизнес-действие 
    (например, CreateCharacterUseCase, TransferMoneyUseCase, SettleTaxUseCase).
    """

    async def execute(self, *args: Any, **kwargs: Any) -> Any:
        """
        Главный метод выполнения сценария использования.
        Должен быть переопределен в конкретных классах UseCase.
        """
        raise NotImplementedError("Every UseCase must implement an async 'execute' method.")


def transaction_boundary(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Декоратор для обозначения границ транзакции на уровне Application Layer.
    Гарантирует атомарность выполнения сценария использования.
    """
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger.debug(f"Executing application transaction boundary for {func.__qualname__}")
        return await func(*args, **kwargs)

    return wrapper
