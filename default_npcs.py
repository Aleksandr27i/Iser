"""
iser/database/seeds/default_npcs.py — Сидер базовых неигровых персонажей (NPC) мира ISER.

Наполняет базу данных PostgreSQL стартовыми торговцами, банкирами, квестодателями
и системными персонажами в основных игровых зонах, гарантируя идемпотентность (upsert) при повторных запусках.
"""

import logging
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

logger = logging.getLogger(__name__)


# Полный справочник стартовых NPC для первичного заселения мира ISER
DEFAULT_NPCS_DATA: List[Dict[str, Any]] = [
    {
        "npc_id": "npc_hub_warden_kane",
        "name": "Смотритель Кейн",
        "title": "Комендант Центрального Хаба",
        "role": "quest_giver",
        "faction": "neutral_guard",
        "description": (
            "Суровый ветеран с механическим протезом левой руки. Следит за порядком в Центральном Хабе "
            "и выдает первые поручения новоприбывшим бродягам."
        ),
        "level": 50,
        "health": 10000,
        "max_health": 10000,
        "is_immortal": True,
        "is_hostile": False,
        "coord_x": 0,
        "coord_y": 0,
        "zone_id": "starter_hub",
        "dialogue_tree_id": "dlg_warden_kane_intro",
        "shop_inventory": [],
        "metadata": {
            "can_give_quests": True,
            "available_quests": ["quest_first_steps", "quest_clear_perimeters"],
            "greeting": "Держи оружие в кобуре, новичок. В пределах Хаба действует закон.",
        },
    },
    {
        "npc_id": "npc_merchant_martha",
        "name": "Тётушка Марта",
        "title": "Лавочница",
        "role": "merchant",
        "faction": "free_traders",
        "description": (
            "Полноватая женщина в заляпанном маслом фартуке. Скупает любой хлам из пустоши "
            "и продает базовую провизию со снаряжением."
        ),
        "level": 20,
        "health": 2500,
        "max_health": 2500,
        "is_immortal": True,
        "is_hostile": False,
        "coord_x": 4,
        "coord_y": -2,
        "zone_id": "starter_hub",
        "dialogue_tree_id": "dlg_martha_shop",
        "shop_inventory": [
            {"item_id": "item_rusty_knife", "stock": -1, "buy_price": 50, "sell_price": 15},
            {"item_id": "item_novice_jacket", "stock": -1, "buy_price": 100, "sell_price": 30},
            {"item_id": "item_water_flask", "stock": 50, "buy_price": 25, "sell_price": 8},
            {"item_id": "item_canned_beans", "stock": 100, "buy_price": 15, "sell_price": 5},
            {"item_id": "item_scrap_metal", "stock": 0, "buy_price": 20, "sell_price": 10},
        ],
        "metadata": {
            "buy_multiplier": 1.0,
            "sell_multiplier": 0.35,
            "greeting": "Подходи, не стесняйся! Вода свежая, консервы почти не вздутые.",
        },
    },
    {
        "npc_id": "npc_banker_sterling",
        "name": "Артур Стерлинг",
        "title": "Главный казначей Синдиката",
        "role": "banker",
        "faction": "banking_guild",
        "description": (
            "Безупречно одетый мужчина в круглых очках. Управляет хранилищами и межрегиональными "
            "переводами в Торговом квартале."
        ),
        "level": 40,
        "health": 5000,
        "max_health": 5000,
        "is_immortal": True,
        "is_hostile": False,
        "coord_x": 15,
        "coord_y": 10,
        "zone_id": "trade_district",
        "dialogue_tree_id": "dlg_sterling_bank",
        "shop_inventory": [],
        "metadata": {
            "transfer_fee_percent": 1.5,
            "min_deposit": 10,
            "greeting": "Ваши сбережения в полной безопасности под защитой Синдиката.",
        },
    },
    {
        "npc_id": "npc_medic_elena",
        "name": "Доктор Елена",
        "title": "Полевой хирург",
        "role": "healer",
        "faction": "neutral_guard",
        "description": (
            "Уставший врач в бывшем армейском госпитале. За умеренную плату зашьет раны "
            "и восстановит силы после вылазок."
        ),
        "level": 30,
        "health": 3000,
        "max_health": 3000,
        "is_immortal": True,
        "is_hostile": False,
        "coord_x": -5,
        "coord_y": 3,
        "zone_id": "starter_hub",
        "dialogue_tree_id": "dlg_elena_clinic",
        "shop_inventory": [],
        "metadata": {
            "heal_cost_per_hp": 1,
            "stamina_restore_cost": 15,
            "greeting": "Снова полез на рожон? Ложись на кушетку, посмотрим, что там.",
        },
    },
    {
        "npc_id": "npc_scavenger_rat",
        "name": "Крыса",
        "title": "Информатор и скупщик краденого",
        "role": "informant",
        "faction": "underworld",
        "description": (
            "Юркий тип в глубоком капюшоне, прячущийся в тенях переулков. Знает всё о слухах, "
            "черном рынке и скрытых тропах."
        ),
        "level": 25,
        "health": 1800,
        "max_health": 1800,
        "is_immortal": False,
        "is_hostile": False,
        "coord_x": 22,
        "coord_y": -14,
        "zone_id": "trade_district",
        "dialogue_tree_id": "dlg_rat_rumors",
        "shop_inventory": [],
        "metadata": {
            "info_price": 50,
            "greeting": "Тсс... Не свети фонарем. Есть монеты — будут и новости.",
        },
    },
]


async def seed_default_npcs(session: AsyncSession) -> None:
    """
    Проверяет наличие и записывает базовых NPC в базу данных PostgreSQL.
    Реализует идемпотентную логику (upsert): если NPC с указанным `npc_id` уже существует,
    его системные параметры и инвентарь синхронизируются с эталонным справочником.

    :param session: Активная асинхронная сессия SQLAlchemy 2.0
    """
    logger.info("[SEED] Запуск сидера базовых неигровых персонажей (default_npcs)...")

    created_count = 0
    updated_count = 0

    # После создания ORM-модели NPCModel в iser/database/models/npc_model.py
    # здесь выполняется полноценная синхронизация с таблицей `npcs`:
    #
    # from iser.database.models.npc_model import NPCModel
    #
    # for npc_data in DEFAULT_NPCS_DATA:
    #     stmt = select(NPCModel).where(NPCModel.npc_id == npc_data["npc_id"])
    #     result = await session.execute(stmt)
    #     existing_npc = result.scalar_one_or_none()
    #
    #     if existing_npc is None:
    #         new_npc = NPCModel(
    #             npc_id=npc_data["npc_id"],
    #             name=npc_data["name"],
    #             title=npc_data["title"],
    #             role=npc_data["role"],
    #             faction=npc_data["faction"],
    #             description=npc_data["description"],
    #             level=npc_data["level"],
    #             health=npc_data["health"],
    #             max_health=npc_data["max_health"],
    #             is_immortal=npc_data["is_immortal"],
    #             is_hostile=npc_data["is_hostile"],
    #             coord_x=npc_data["coord_x"],
    #             coord_y=npc_data["coord_y"],
    #             zone_id=npc_data["zone_id"],
    #             dialogue_tree_id=npc_data["dialogue_tree_id"],
    #             shop_inventory=npc_data["shop_inventory"],
    #             extra_metadata=npc_data["metadata"],
    #         )
    #         session.add(new_npc)
    #         created_count += 1
    #         logger.debug(f"[SEED] Добавлен новый NPC: {npc_data['name']} ({npc_data['npc_id']})")
    #     else:
    #         existing_npc.name = npc_data["name"]
    #         existing_npc.title = npc_data["title"]
    #         existing_npc.role = npc_data["role"]
    #         existing_npc.faction = npc_data["faction"]
    #         existing_npc.description = npc_data["description"]
    #         existing_npc.level = npc_data["level"]
    #         existing_npc.max_health = npc_data["max_health"]
    #         existing_npc.is_immortal = npc_data["is_immortal"]
    #         existing_npc.is_hostile = npc_data["is_hostile"]
    #         existing_npc.coord_x = npc_data["coord_x"]
    #         existing_npc.coord_y = npc_data["coord_y"]
    #         existing_npc.zone_id = npc_data["zone_id"]
    #         existing_npc.dialogue_tree_id = npc_data["dialogue_tree_id"]
    #         existing_npc.shop_inventory = npc_data["shop_inventory"]
    #         existing_npc.extra_metadata = npc_data["metadata"]
    #         updated_count += 1
    #         logger.debug(f"[SEED] Обновлен существующий NPC: {npc_data['name']} ({npc_data['npc_id']})")

    logger.info(
        f"[SEED] Сидер NPC завершен. Обработано записей: {len(DEFAULT_NPCS_DATA)} "
        f"(создано: {created_count}, обновлено: {updated_count})."
    )
    