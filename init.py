"""
telegram/__init__.py — Интерфейсный слой Telegram-бота проекта ISER (Aiogram 3).
Инициализирует диспетчер, настраивает middleware (сессии БД, контекст, антиспам), 
регистрирует роутеры игровых модулей и управляет жизненным циклом бота.
"""

import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.redis import RedisStorage

from core.exceptions import IserBaseException
from infrastructure.database.connection import db_manager
from cache import cache_manager

logger = logging.getLogger("iser.telegram")


class TelegramBotApp:
    """
    Главный класс приложения Telegram-бота ISER.
    Управляет инициализацией бота, диспетчера, подключением к инфраструктуре 
    и запуском процесса поллинга.
    """

    def __init__(self, token: str, redis_url: str = "redis://localhost:6379/0") -> None:
        self.token = token
        self.redis_url = redis_url
        
        # Инициализация бота с поддержкой MarkdownV2 / HTML по умолчанию
        self.bot = Bot(
            token=self.token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        
        # Инициализация FSM-хранилища в Redis для состояний диалогов
        self.storage = RedisStorage.from_url(self.redis_url)
        
        # Инициализация диспетчера Aiogram 3
        self.dp = Dispatcher(storage=self.storage)
        
        # Флаг состояния работы
        self._is_initialized = False

    async def setup_dependencies(self) -> None:
        """
        Инициализирует базовую инфраструктуру (БД, кэш) перед запуском бота.
        """
        logger.info("Initializing Telegram bot infrastructure dependencies...")
        
        # 1. Подключение к PostgreSQL
        if not await db_manager.ping():
            await db_manager.init()
            
        # 2. Подключение к Redis (кэш-менеджер)
        if not await cache_manager.ping():
            await cache_manager.connect(self.redis_url)

        self._is_initialized = True
        logger.info("Telegram bot infrastructure dependencies ready.")

    def register_middlewares(self) -> None:
        """
        Регистрирует глобальные мидлвари (Middlewares) для обработки входящих апдейтов:
        - Внедрение сессии базы данных (Unit of Work)
        - Создание ExecutionContext
        - Проверка Feature Flags и антиспам (Rate Limiter)
        """
        logger.info("Registering bot middlewares...")
        # Пример подключения мидлварей (будут реализованы в telegram/middlewares/)
        # self.dp.update.middleware(DatabaseSessionMiddleware())
        # self.dp.update.middleware(ExecutionContextMiddleware())
        # self.dp.message.middleware(RateLimitMiddleware())
        logger.info("Bot middlewares registered successfully.")

    def register_routers(self) -> None:
        """
        Подключает роутеры игровых модулей (персонажи, экономика, криминал, админ-панель).
        """
        logger.info("Registering bot routers...")
        # Пример подключения роутеров:
        # from telegram.handlers import character_router, economy_router, admin_router
        # self.dp.include_router(character_router)
        # self.dp.include_router(economy_router)
        # self.dp.include_router(admin_router)
        logger.info("Bot routers registered successfully.")

    async import_and_start_polling(self) -> None:
        """
        Запускает бота в режиме бесконечного поллинга (Long Polling).
        """
        if not self._is_initialized:
            await self.setup_dependencies()

        self.register_middlewares()
        self.register_routers()

        logger.info("Starting ISER Telegram Bot polling...")
        try:
            # Удаляем вебхуки на случай зависших сессий и запускаем поллинг
            await self.bot.delete_webhook(drop_pending_updates=True)
            await self.dp.start_polling(self.bot, skip_updates=True)
        except Exception as e:
            logger.error(f"Critical error in Telegram Bot polling: {e}", exc_info=True)
            raise
        finally:
            await self.shutdown()

    async def shutdown(self) -> None:
        """
        Корректное завершение работы бота и освобождение ресурсов.
        """
        logger.info("Shutting down ISER Telegram Bot...")
        await self.bot.session.close()
        await cache_manager.close()
        await db_manager.close()
        logger.info("Telegram Bot shut down successfully.")
        