import logging
from dataclasses import dataclass
from aiogram import Bot, Dispatcher
from sqlalchemy.ext.asyncio import AsyncEngine

from config import config
from bot import create_bot, create_dispatcher
from infrastructure.database.connection import create_db_engine, create_session_maker

logger = logging.getLogger("iser.bootstrap")


@dataclass
class AppContainer:
    """
    Контейнер зависимостей приложения. 
    Хранит ссылки на ключевые сервисы для доступа по всему проекту.
    """
    bot: Bot
    dispatcher: Dispatcher
    db_engine: AsyncEngine
    # Здесь в последующих фазах появятся Redis, Scheduler и т.д.


async def bootstrap_application() -> AppContainer:
    """
    Последовательно инициализирует все подсистемы проекта ISER.
    """
    logger.info("Starting bootstrap process...")

    # 1. Инициализация базы данных (PostgreSQL)
    logger.info(f"Connecting to database at {config.DATABASE_URL.split('@')[-1]}...")
    db_engine = create_db_engine(config.DATABASE_URL)
    session_maker = create_session_maker(db_engine)
    
    # Проверка соединения с базой данных
    async with db_engine.begin() as conn:
        await conn.run_sync(lambda sync_conn: None)
    logger.info("Database connection established successfully.")

    # 2. Инициализация Telegram Bot и Dispatcher
    bot = create_bot()
    dp = create_dispatcher()

    # Сюда в будущем можно добавить регистрацию роутеров, мидлварей и сервисов:
    # from presentation.handlers import register_all_handlers
    # register_all_handlers(dp)

    logger.info("Bootstrap process completed successfully.")

    return AppContainer(
        bot=bot,
        dispatcher=dp,
        db_engine=db_engine
    )
    