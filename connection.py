"""
infrastructure/database/connection.py — Управление подключениями и сессиями БД (PostgreSQL Async).
Использует SQLAlchemy 2.0 и asyncpg для обеспечения высокопроизводительного 
асинхронного доступа к базе данных.
"""

import os
import logging
from typing import AsyncIterator, Optional, Any
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
    AsyncEngine,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text

from core.exceptions import DatabaseError

logger = logging.getLogger("iser.infrastructure.database.connection")


class DatabaseManager:
    """
    Менеджер асинхронных подключений к базе данных PostgreSQL.
    Управляет жизненным циклом движка SQLAlchemy (AsyncEngine) 
    и фабрикой сессий (async_sessionmaker).
    """

    def __init__(self, database_url: Optional[str] = None) -> None:
        # Читаем URL из аргумента или переменных окружения
        self._database_url: str = database_url or os.getenv(
            "DATABASE_URL",
            "postgresql+asyncpg://postgres:postgres@localhost:5432/iser_db"
        )
        self._engine: Optional[AsyncEngine] = None
        self._session_maker: Optional[async_sessionmaker[AsyncSession]] = None

    @property
    def engine(self) -> AsyncEngine:
        """Возвращает инициализированный экземпляр AsyncEngine."""
        if self._engine is None:
            raise DatabaseError(
                message="Database engine has not been initialized. Call init() first.",
                user_message="⚠️ Ошибка инициализации базы данных."
            )
        return self._engine

    @property
    def session_maker(self) -> async_sessionmaker[AsyncSession]:
        """Возвращает фабрику асинхронных сессий."""
        if self._session_maker is None:
            raise DatabaseError(
                message="Session maker has not been initialized. Call init() first.",
                user_message="⚠️ Ошибка фабрики сессий базы данных."
            )
        return self._session_maker

    async def init(
        self,
        database_url: Optional[str] = None,
        echo: bool = False,
        pool_size: int = 20,
        max_overflow: int = 10
    ) -> None:
        """
        Инициализирует асинхронный движок базы данных и пул соединений.
        
        :param database_url: Строка подключения SQLAlchemy asyncpg.
        :param echo: Включить ли логирование SQL-запросов.
        :param pool_size: Размер пула соединений.
        :param max_overflow: Максимальное количество дополнительных соединений сверх pool_size.
        """
        if database_url:
            self._database_url = database_url

        logger.info("Initializing PostgreSQL async engine and connection pool...")
        try:
            self._engine = create_async_engine(
                self._database_url,
                echo=echo,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_pre_ping=True,  # Проверка жизнеспособности соединения перед использованием
            )

            self._session_maker = async_sessionmaker(
                bind=self._engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=False,
                autocommit=False,
            )

            # Проверяем соединение
            async with self._engine.begin() as conn:
                await conn.execute(text("SELECT 1"))

            logger.info("PostgreSQL database connection established successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize database connection: {e}", exc_info=True)
            raise DatabaseError(
                message=f"Could not connect to PostgreSQL: {str(e)}",
                user_message="⚠️ Не удалось установить соединение с базой данных."
            )

    async def close(self) -> None:
        """
        Корректно закрывает все соединения с базой данных и останавливает движок.
        """
        if self._engine is not None:
            logger.info("Closing PostgreSQL database engine and connection pool...")
            await self._engine.dispose()
            self._engine = None
            self._session_maker = None
            logger.info("Database connections closed successfully.")

    async def ping(self) -> bool:
        """
        Проверяет доступность базы данных (Health Check).
        
        :return: True, если база отвечает, иначе False.
        """
        if self._engine is None:
            return False
        try:
            async with self._engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database ping health check failed: {e}")
            return False


# Глобальный синглтон менеджера базы данных
db_manager = DatabaseManager()


async def get_async_session() -> AsyncIterator[AsyncSession]:
    """
    Асинхронный генератор сессий для использования в мидлварях, хендлерах и сервисах.
    Обеспечивает автоматическое закрытие сессии, фиксацию транзакции (commit) 
    при успехе или откат (rollback) при возникновении ошибок.
    
    Пример использования:
        async with get_async_session() as session:
            # выполнение запросов
    """
    session = db_manager.session_maker()
    try:
        yield session
        await session.commit()
    except SQLAlchemyError as e:
        await session.rollback()
        logger.error(f"Database session error occurred, rolled back: {e}", exc_info=True)
        raise DatabaseError(
            message=f"SQLAlchemy database error: {str(e)}",
            user_message="⚠️ Ошибка выполнения операции с базой данных."
        )
    except Exception as e:
        await session.rollback()
        logger.error(f"Unexpected error in database session, rolled back: {e}", exc_info=True)
        raise
    finally:
        await session.close()
        