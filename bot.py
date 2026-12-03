import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage

from config import config

logger = logging.getLogger("iser.telegram")


def create_bot() -> Bot:
    """
    Создает и настраивает объект Telegram Bot.
    """
    logger.info("Initializing Telegram Bot instance...")
    
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    return bot


def create_dispatcher() -> Dispatcher:
    """
    Создает и настраивает главный Dispatcher приложения.
    Подключает FSM-хранилище (Redis или Memory в зависимости от настроек).
    """
    logger.info("Initializing Telegram Dispatcher...")

    # Выбор хранилища FSM (Redis для production / Memory для локальной разработки)
    if config.USE_REDIS and config.REDIS_URL:
        storage = RedisStorage.from_url(config.REDIS_URL)
        logger.info("FSM Storage: RedisStorage enabled.")
    else:
        storage = MemoryStorage()
        logger.info("FSM Storage: MemoryStorage enabled.")

    dp = Dispatcher(storage=storage)

    # Регистрация системных мидлварей и роутеров будет происходить в app/bootstrap.py
    return dp
    