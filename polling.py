"""
telegram/polling.py — Скрипт запуска Telegram-бота в режиме Long Polling для проекта ISER.
Отвечает за инициализацию инфраструктуры (PostgreSQL, Redis), сборку приложения 
и запуск бесконечного цикла получения обновлений с обработкой сигналов завершения.
"""

import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher

from telegram.bot_factory import BotFactory
from telegram.dispatcher import create_dispatcher
from infrastructure.database.connection import db_manager
from cache import cache_manager
from core.exceptions import IserBaseException

# Базовая настройка логирования для консольного вывода
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("iser.telegram.polling")


async def main() -> None:
    """
    Главная асинхронная функция инициализации и запуска бота в режиме Long Polling.
    """
    logger.info("Initializing ISER MMORPG Telegram Bot (Long Polling mode)...")

    bot = None
    try:
        # 1. Создаем бота и диспетчер через фабрику
        bot, dp = BotFactory.create_application()

        # 2. Инициализируем инфраструктурные подключения (PostgreSQL & Redis)
        logger.info("Connecting to PostgreSQL and Redis cache...")
        if not await db_manager.ping():
            await db_manager.init()
        
        if not await cache_manager.ping():
            await cache_manager.connect()

        # 3. Удаляем вебхуки на случай их предыдущей установки и сбрасываем старые апдейты
        logger.info("Dropping pending updates and clearing any active webhooks...")
        await bot.delete_webhook(drop_pending_updates=True)

        # 4. Запускаем цикл поллинга
        logger.info("Starting polling loop. ISER bot is now online and ready for players.")
        await dp.start_polling(
            bot,
            skip_updates=True,
            allowed_updates=dp.resolve_used_update_types()
        )

    except (KeyboardInterrupt, SystemExit):
        logger.info("Received stop signal (KeyboardInterrupt). Shutting down...")
    except Exception as e:
        logger.error(f"Critical error during bot execution: {e}", exc_info=True)
        sys.exit(1)
    finally:
        # 5. Корректное освобождение ресурсов (Graceful Shutdown)
        logger.info("Releasing database and cache connections...")
        if bot and bot.session:
            await bot.session.close()
        await cache_manager.close()
        await db_manager.close()
        logger.info("ISER Telegram Bot stopped successfully. All connections closed.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot application process terminated.")
        