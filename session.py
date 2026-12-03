"""
infrastructure/database/session.py — Паттерн Unit of Work и управление транзакциями БД проекта ISER.
Обеспечивает атомарность сложных бизнес-операций, управление сессиями SQLAlchemy 2.0 
и декораторы автоматического коммита/отката транзакций.
"""

import logging
from typing import AsyncIterator, Optional, Callable, Any, TypeVar, Awaitable
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.connection import db_manager
from core.exceptions import DatabaseError, IserBaseException
from core.result import OperationResult

logger = logging.getLogger("iser.infrastructure.database.session")

T = TypeVar("T")


class UnitOfWork:
    """
    Менеджер транзакций (Unit of Work). 
    Объединяет операции с репозиториями в рамках единой транзакции базы данных.
    """

    def __init__(self, session: Optional[AsyncSession] = None) -> None:
        self._session: Optional[AsyncSession] = session
        self._is_external_session: bool = session is not None

    async def __aenter__(self) -> AsyncSession:
        if self._session is None:
            self._session = db_manager.session_maker()
        return self._session

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._is_external_session:
            # Если сессия была передана извне, мы не закрываем ее здесь
            return

        if self._session is not None:
            try:
                if exc_type is not None:
                    logger.warning(f"Exception detected in UnitOfWork scope ({exc_val}), rolling back transaction...")
                    await self._session.rollback()
                else:
                    await self._session.commit()
            except Exception as e:
                logger.error(f"Failed to commit transaction in UnitOfWork: {e}", exc_info=True)
                await self._session.rollback()
                raise DatabaseError(
                    message=f"Transaction commit failed: {str(e)}",
                    user_message="⚠️ Ошибка сохранения данных в базе данных."
                )
            finally:
                await self._session.close()
                self._session = None

    @property
    def session(self) -> AsyncSession:
        """Возвращает текущую активную сессию."""
        if self._session is None:
            raise DatabaseError(
                message="UnitOfWork session is not active. Use 'async with UnitOfWork() as session:'.",
                user_message="⚠️ Сессия базы данных не активна."
            )
        return self._session

    async def commit(self) -> None:
        """Принудительно фиксирует текущую транзакцию."""
        if self._session:
            await self._session.commit()

    async def rollback(self) -> None:
        """Принудительно откатывает текущую транзакцию."""
        if self._session:
            await self._session.rollback()


def transactional(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """
    Декоратор для автоматического управления транзакцией базы данных в сервисных методах.
    Создает сессию, открывает транзакцию, делает commit при успешном завершении 
    или rollback при возникновении исключений.
    
    Пример использования:
        @transactional
        async def transfer_money_service(sender_id: int, receiver_id: int, amount: float, session: AsyncSession = None):
            ...
    """
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        # Если сессия уже передана в аргументах, просто выполняем функцию
        if "session" in kwargs and kwargs["session"] is not None:
            return await func(*args, **kwargs)

        async with UnitOfWork() as session:
            # Автоматически внедряем сессию в аргументы функции, если она ее принимает
            kwargs["session"] = session
            try:
                result = await func(*args, **kwargs)
                
                # Если функция возвращает OperationResult со статусом ошибки, выполняем rollback
                if isinstance(result, OperationResult) and result.is_failure:
                    await session.rollback()
                
                return result
            except Exception as e:
                await session.rollback()
                logger.error(f"Error in transactional function '{func.__name__}': {e}", exc_info=True)
                raise

    return wrapper
