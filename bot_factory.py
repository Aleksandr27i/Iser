"""
telegram/bot_factory.py — Фабрика сборки экземпляра Telegram-бота проекта ISER.
Инкапсулирует логику создания и конфигурации бота (Bot), диспетчера (Dispatcher) 
и параметров окружения для запуска приложения.
"""

import os
import logging
from typing import Optional, Tuple
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from telegram.dispatcher import create_dispatcher
from core.exceptions import IserBaseException

logger = logging.getLogger("iser.telegram.bot_factory")


class BotFactoryError(IserBaseException):
    """Ошибки конфигурации и создания бота."""
    default_message = "Ошибка инициализации фабрики бота."
    default_error_code = "BOT_FACTORY_ERROR"


class BotFactory:
    """
    Фабрика для создания и сборки компонентов Telegram-бота (Bot & Dispatcher).
    """

    @staticmethod
    def create_bot(token: Optional[str] = None) -> Bot:
        """
        Создает и настраивает экземпляр бота Aiogram с параметрами по умолчанию.
        
        :param token: Токен Telegram-бота (если не передан, читается из переменной окружения BOT_TOKEN).
        :return: Настроенный экземпляр Bot.
        """
        bot_token = token or os.getenv("BOT_TOKEN")
        if not bot_token:
            logger.error("Telegram Bot Token is missing in environment variables.")
            raise BotFactoryError(
                message="Telegram Bot Token is missing. Set BOT_TOKEN environment variable.",
                user_message="⚠️ Ошибка конфигурации: не задан токен Telegram-бота."
            )

        logger.info("Initializing Aiogram Bot instance...")
        return Bot(
            token=bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )

    @classmethod
    def create_application(
        cls,
        token: Optional[str] = None,
        redis_url: Optional[str] = None
    ) -> Tuple[Bot, Dispatcher]:
        """
        Создает полную рабочую пару: экземпляр бота и настроенный диспетчер.
        
        :param token: Токен Telegram-бота.
        :param redis_url: URL подключения к Redis для FSM и кэша.
        :return: Кортеж (Bot, Dispatcher).
        """
        logger.info("Building complete Telegram bot application bundle...")
        
        bot = cls.create_bot(token)
        
        r_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        dp = create_dispatcher(redis_url=r_url)
        
        logger.info("Telegram bot application bundle is fully configured and ready.")
        return bot, dp
        