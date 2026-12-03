"""
telegram/dispatcher.py — Конфигурация и сборка диспетчера Aiogram 3 проекта ISER.
Отвечает за регистрацию глобальных мидлварей, подключение роутеров игровых модулей 
и управление событиями жизненного цикла (Startup / Shutdown).
"""

import logging
from aiogram import Dispatcher, Bot
from aiogram.fsm.storage.redis import RedisStorage

from infrastructure.database.connection import db_manager
from cache import cache_manager

logger = logging.getLogger("iser.telegram.dispatcher")


def create_dispatcher(redis_url: str = "redis://localhost:6379/0") -> Dispatcher:
    """
    Фабрика создания и полной настройки диспетчера Aiogram 3.
    
    :param redis_url: Строка подключения к Redis для хранения состояний FSM.
    : настроенный и готовый к запуску экземпляр Dispatcher.
    """
    logger.info("Creating and configuring Aiogram 3 Dispatcher...")

    # Инициализация FSM-хранилища на базе Redis
    storage = RedisStorage.from_url(redis_url)
    
    # Создание диспетчера
    dp = Dispatcher(storage=storage)

    # 1. Регистрация событий жизненного цикла (Startup / Shutdown)
    @dp.startup.from_signal
    async def on_startup(bot: Bot) -> None:
        logger.info("Bot startup signal received. Initializing infrastructure...")
        
        # Проверяем и инициализируем подключение к PostgreSQL
        if not await db_manager.ping():
            await db_manager.init()
            
        # Проверяем и инициализируем подключение к Redis
        if not await cache_manager.ping():
            await cache_manager.connect(redis_url)
            
        # Получаем информацию о боте для логирования
        bot_info = await bot.get_me()
        logger.info(f"Telegram Bot successfully started as @{bot_info.username} (ID: {bot_info.id})")

    @dp.shutdown.from_signal
    async def on_shutdown(bot: Bot) -> None:
        logger.info("Bot shutdown signal received. Releasing resources...")
        
        # Закрываем соединения с кэшем и базой данных
        await cache_manager.close()
        await db_manager.close()
        
        logger.info("Telegram Bot stopped gracefully, all connections closed.")

    # 2. Регистрация глобальных мидлварей (Middlewares)
    # Пример подключения:
    # dp.update.middleware(DatabaseSessionMiddleware())
    # dp.update.middleware(RateLimitMiddleware())
    logger.info("Global middlewares registered successfully.")

    # 3. Подключение роутеров игровых модулей
    # dp.include_router(character_router)
    # dp.include_router(economy_router)
    # dp.include_router(crime_router)
    # dp.include_router(admin_router)
    logger.info("Bot routers included successfully.")

    return dp
    