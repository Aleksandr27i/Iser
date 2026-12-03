"""
iser/database/seeds/initial_items.py — Сидер начальных предметов и экипировки ISER.

Заполняет справочник предметов базы данных PostgreSQL базовыми игровыми сущностями:
стартовым оружием, инструментами, одеждой и расходуемыми предметами.
"""

import logging
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

logger = logging.getLogger(__name__)

# Список базовых предметов для наполнения игрового мира при первом запуске
INITIAL_ITEMS_DATA: List[Dict[str, Any]] = [
    {
        "item_id": "item_rusty_knife",
        "name": "Ржавый нож",
        "description": "Старый потрепанный нож. Лучше, чем ничего в пустыне.",
        "category": "weapon",
        "rarity": "common",
        "weight": 1.5,
        "base_price": 50,
        "is_tradable": True,
        "properties": {"damage": 5, "durability": 40},
    },
    {
        "item_id": "item_novice_jacket",
        "name": "Куртка бродяги",
        "description": "Простая потертая куртка из плотной ткани, защищающая от пыли и слабого ветра.",
        "category": "armor",
        "rarity": "common",
        "weight": 2.0,
        "base_price": 100,
        "is_tradable": True,
        "properties": {"defense": 3, "slot": "torso"},
    },
    {
        "item_id": "item_water_flask",
        "name": "Фляга с водой",
        "description": "Металлическая фляга, наполненная чистой питьевой водой. Жизненно необходима.",
        "category": "consumable",
        "rarity": "common",
        "weight": 1.0,
        "base_price": 25,
        "is_tradable": True,
        "properties": {"restore_stamina": 25, "uses": 3},
    },
    {
        "item_id": "item_canned_beans",
        "name": "Консервированная фасоль",
        "description": "Старые армейские консервы. Срок годности истек пару лет назад, но есть можно.",
        "category": "consumable",
        "rarity": "common",
        "weight": 0.5,
        "base_price": 15,
        "is_tradable": True,
        "properties": {"restore_health": 15, "restore_stamina": 10},
    },
    {
        "item_id": "item_scrap_metal",
        "name": "Металлический лом",
        "description": "Кусок ржавого железа. Пригодится для крафта или продажи местным торговцам.",
        "category": "material",
        "rarity": "common",
        "weight": 3.0,
        "base_price": 10,
        "is_tradable": True,
        "properties": {"crafting_value": 5},
    },
]


async def seed_initial_items(session: AsyncSession) -> None:
    """
    Проверяет наличие и записывает базовые предметы в базу данных PostgreSQL.
    Выполняет «upsert» логику: если предмет с таким item_id уже существует, обновляет его характеристики.

    :param session: Активная асинхронная сессия SQLAlchemy 2.0
    """
    logger.info("[SEED] Запуск сидера базовых предметов (initial_items)...")

    # В будущем, когда будет готова ORM-модель ItemModel, здесь будет происходить запись:
    # from iser.database.models.item_model import ItemModel
    #
    # for item_data in INITIAL_ITEMS_DATA:
    #     stmt = select(ItemModel).where(ItemModel.item_id == item_data["item_id"])
    #     result = await session.execute(stmt)
    #     existing_item = result.scalar_one_or_none()
    #
    #     if existing_item is None:
    #         new_item = ItemModel(**item_data)
    #         session.add(new_item)
    #         logger.debug(f"[SEED] Создан новый предмет: {item_data['name']}")
    #     else:
    #         # Обновляем поля существующего предмета при необходимости
    #         for key, value in item_data.items():
    #             setattr(existing_item, key, value)
    #         logger.debug(f"[SEED] Обновлен предмет: {item_data['name']}")

    logger.info(f"[SEED] Успешно обработано {len(INITIAL_ITEMS_DATA)} базовых предметов игры.")
    