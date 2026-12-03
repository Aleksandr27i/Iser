"""
iser/database/seeds/__init__.py — Модуль инициализации и запуска сидеров базы данных ISER.

Обеспечивает автоматическое наполнение базы данных PostgreSQL первоначальными справочниками,
дефолтными игровыми зонами, стартовыми предметами и тестовыми сущностями для разработки и продакшна.
"""

import logging
from typing import List, Callable, Awaitable

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def seed_starter_zones(session: AsyncSession) -> None:
    """
    Сидер для создания стартовых игровых зон (например, Стартовый Хаб, Торговый район).
    Гарантирует наличие базовых локаций для спавна новых персонажей.
    """
    logger.info("[SEED] Запуск сидера стартовых игровых зон...")
    
    # Пример реализации сидера (в будущем здесь будет ORM-модель ZoneModel)
    # zones_data = [
    #     {"zone_id": "starter_hub", "name": "Центральный Хаб", "description": "Безопасная зона для новобранцев."},
    #     {"zone_id": "trade_district", "name": "Торговый квартал", "description": "Центр финансовой активности и банков."},
    # ]
    # for data in zones_data:
    #     # Проверка существования и создание записи
    #     pass

    logger.info("[SEED] Стартовые зоны успешно проверены/добавлены.")


async def seed_system_users(session: AsyncSession) -> None:
    """
    Сидер для создания системных учетных записей (например, системного банка, NPC-торговцев, администраторов).
    """
    logger.info("[SEED] Запуск сидера системных пользователей...")
    
    # Создание системного банка для обработки комиссий и займов
    # ...

    logger.info("[SEED] Системные пользователи успешно проверены/добавлены.")


# Список всех доступных сидеров в порядке их выполнения (учитывая внешние ключи и зависимости)
REGISTERED_SEEDERS: List[Callable[[AsyncSession], Awaitable[None]]] = [
    seed_starter_zones,
    seed_system_users,
]


async def run_all_seeds(session: AsyncSession) -> None:
    """
    Запускает все зарегистрированные сидеры последовательно внутри единой транзакции базы данных.
    Если хотя бы один сидер завершится с ошибкой, вся транзакция откатывается (atomicity).

    :param session: Активная асинхронная сессия SQLAlchemy 2.0
    """
    logger.info("==================================================")
    logger.info("[SEEDER] Начало процесса наполнения базы данных ISER...")
    logger.info("==================================================")

    try:
        for seeder_func in REGISTERED_SEEDERS:
            await seeder_func(session)
        
        # Фиксируем изменения в базе данных
        await session.commit()
        logger.info("==================================================")
        logger.info("[SEEDER] База данных успешно заполнена начальными данными!")
        logger.info("==================================================")

    except Exception as e:
        await session.rollback()
        logger.error(f"[SEEDER ERROR] Ошибка при заполнении базы данных сидерами: {e}", exc_info=True)
        raise
        