"""
app/registry.py — Реестр компонентов приложения ISER.
Отвечает за регистрацию Telegram-роутеров, мидлварей, фильтров и обработчиков.
"""

import logging
from aiogram import Dispatcher

from app.container import ApplicationContainer

logger = logging.getLogger("iser.registry")


def register_middlewares(dp: Dispatcher, container: ApplicationContainer) -> None:
    """
    Регистрирует глобальные мидлвари (middleware) для диспетчера Telegram.
    Например: внедрение сессии базы данных, проверка авторизации, ограничение частоты запросов.
    """
    logger.info("Registering application middlewares...")

    # Пример подключения мидлвари (в последующих фазах):
    # from presentation.middlewares.db_session import DatabaseSessionMiddleware
    # dp.update.middleware(DatabaseSessionMiddleware(container.session_maker))
    
    # dp.update.middleware(ThrottlingMiddleware())

    logger.info("Middlewares successfully registered.")


def register_routers(dp: Dispatcher) -> None:
    """
    Регистрирует все роутеры хендлеров из презентационного слоя и игровых модулей.
    """
    logger.info("Registering application routers...")

    # Пример подключения базовых роутеров (будут созданы на следующих фазах):
    # from presentation.handlers.start import router as start_router
    # from presentation.handlers.profile import router as profile_router
    # dp.include_router(start_router)
    # dp.include_router(profile_router)

    logger.info("Routers successfully registered.")


def setup_application_registry(dp: Dispatcher, container: ApplicationContainer) -> None:
    """
    Главная функция инициализации реестра: связывает диспетчер с роутерами и мидлварями.
    Вызывается на этапе bootstrap приложения.
    """
    logger.info("Setting up application registry...")

    register_middlewares(dp, container)
    register_routers(dp)

    logger.info("Application registry setup completed successfully.")
    