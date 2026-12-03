"""
app/container.py — Контейнер зависимостей и сервисов приложения ISER.
Обеспечивает централизованный доступ к инфраструктуре, фабрикам сессий и игровым сервисам.
"""

import logging
from aiogram import Bot, Dispatcher
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

logger = logging.getLogger("iser.container")


class ApplicationContainer:
    """
    Главный контейнер зависимостей проекта ISER.
    Инициализируется на этапе bootstrap и передается в мидлвари или контекст выполнения.
    """

    def __init__(
        self,
        bot: Bot,
        dispatcher: Dispatcher,
        db_engine: AsyncEngine,
        session_maker: async_sessionmaker
    ):
        self.bot = bot
        self.dispatcher = dispatcher
        self.db_engine = db_engine
        self.session_maker = session_maker
        
 реестр игровых сервисов модулей (economy, life, business и т.д.)
        self._services: dict[str, object] = {}

        logger.info("ApplicationContainer initialized successfully.")

    def register_service(self, name: str, service_instance: object) -> None:
        """
        Регистрирует игровой сервис в контейнере зависимостей.
        """
        if name in self._services:
            logger.warning(f"Service '{name}' is already registered and will be overwritten.")
        self._services[name] = service_instance
        logger.debug(f"Service registered: {name}")

    def get_service(self, name: str) -> object:
        """
        Возвращает зарегистрированный сервис по его уникальному имени.
        """
        service = self._services.get(name)
        if not service:
            raise KeyError(f"Service '{name}' is not registered in the ApplicationContainer.")
        return service

    async def shutdown(self) -> None:
        """
        Асинхронно освобождает все ресурсы контейнера (пул БД, сессия бота и т.д.).
        """
        logger.info("Shutting down ApplicationContainer resources...")

        # 1. Закрытие сессии Telegram-бота
        if self.bot and self.bot.session:
            try:
                await self.bot.session.close()
                logger.info("Telegram bot session successfully closed.")
            except Exception as e:
                logger.error(f"Error closing bot session: {e}")

        # 2. Закрытие соединений с базой данных PostgreSQL
        if self.db_engine:
            try:
                await self.db_engine.dispose()
                logger.info("Database engine connections successfully disposed.")
            except Exception as e:
                logger.error(f"Error disposing database engine: {e}")

        logger.info("ApplicationContainer shutdown completed.")
        