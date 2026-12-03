import asyncio
import logging
import sys
from pathlib import Path

# Добавляем корневую директорию в путь поиска модулей, если требуется
sys.path.append(str(Path(__file__).resolve().parent))

from config import config
from infrastructure.logging.logger import setup_logging
from app.bootstrap import bootstrap_application
from app.lifecycle import run_application_lifecycle


async def main() -> None:
    """
    Главная точка входа в проект ISER — Real Life Simulator.
    Инициализирует окружение, собирает контейнер зависимостей и запускает приложение.
    """
    # 1. Настройка системы логирования
    setup_logging(level=config.LOG_LEVEL, log_file=config.LOG_FILE_PATH)
    logger = logging.getLogger("iser.main")
    
    logger.info("=" * 50)
    logger.info("Initializing ISER — Real Life Simulator (Phase 1)")
    logger.info(f"Environment: {config.ENVIRONMENT}")
    logger.info("=" * 50)

    app_container = None

    try:
        # 2. Инициализация и сборка инфраструктурных компонентов (БД, Redis, Планировщик, Бот)
        logger.info("Bootstrapping application components...")
        app_container = await bootstrap_application()
        logger.info("Application successfully bootstrapped.")

        # 3. Запуск жизненного цикла приложения (Polling / Webhook + Scheduler)
        logger.info("Starting application lifecycle...")
        await run_application_lifecycle(app_container)

    except Exception as e:
        logger.critical(f"Critical error during application execution: {e}", exc_info=True)
        sys.exit(1)
        
    finally:
        # 4. Корректное завершение работы (освобождение пула соединений БД, Redis и т.д.)
        if app_container and hasattr(app_container, "shutdown"):
            logger.info("Shutting down application gracefully...")
            await app_container.shutdown()
            logger.info("Application stopped safely.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.getLogger("iser.main").info("Application stopped by user (KeyboardInterrupt).")
        