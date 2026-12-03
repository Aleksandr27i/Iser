"""
app/application.py — Главный класс приложения ISER.
Инкапсулирует инициализацию, запуск и жизненный цикл всей системы.
"""

import logging
from aiogram import Bot, Dispatcher

from config import config
from infrastructure.logging.logger import setup_logging
from app.bootstrap import bootstrap_application
from app.registry import setup_application_registry
from app.container import ApplicationContainer

logger = logging.getLogger("iser.application")


class Application:
    """
    Главный оркестратор жизненного цикла и компонентов приложения ISER.
    Управляет инициализацией, запуском и корректным завершением работы.
    """

    def __init__(self) -> None:
        self.container: ApplicationContainer | None = None
        self._is_running: bool = False

    async def initialize(self) -> None:
        """
        Инициализирует логирование, собирает контейнер зависимостей и регистрирует компоненты.
        """
        logger.info("Initializing ISER Application...")

        # 1. Настройка системы логирования
        setup_logging(level=config.LOG_LEVEL, log_file=config.LOG_FILE_PATH)
        logger.info(f"Environment: {config.ENVIRONMENT}")

        # 2. Сборка контейнера через bootstrap (БД, бот, диспетчер)
        self.container = await bootstrap_application()

        # 3. Регистрация роутеров, мидлварей и обработчиков в диспетчере
        setup_application_registry(self.container.dispatcher, self.container)

        logger.info("Application successfully initialized.")

    async def start(self) -> None:
        """
        Запускает жизненный цикл приложения: Telegram Polling / Webhook и фоновые процессы.
        """
        if not self.container:
            raise RuntimeError("Application is not initialized. Call initialize() first.")

        self._is_running = True
        bot: Bot = self.container.bot
        dp: Dispatcher = self.container.dispatcher

        try:
            # Получение информации о боте для подтверждения токена
            bot_info = await bot.get_me()
            logger.info(f"Bot started successfully: @{bot_info.username} (ID: {bot_info.id})")

            # Очистка зависших вебхуков и запуск поллинга
            await bot.delete_webhook(drop_pending_updates=True)
            logger.info("Starting Telegram polling loop...")
            
            await dp.start_polling(bot)

        except Exception as e:
            logger.critical(f"Critical error during application execution: {e}", exc_info=True)
            raise
        finally:
            await self.shutdown()

    async def shutdown(self) -> None:
        """
        Корректное завершение работы приложения (Graceful Shutdown).
        Освобождает пул соединений БД, закрывает сессию бота.
        """
        if not self._is_running:
            return

        logger.info("Shutting down ISER Application gracefully...")
        self._is_running = False

        if self.container:
            await self.container.shutdown()

        logger.info("Application stopped safely.")
        