"""
domain/entities/item.py — Доменная сущность предмета и инвентаря в ISER.
Описывает структуру предметов, типы (оружие, броня, расходники), 
характеристики прочности и их влияние на параметры персонажа.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any


class ItemType(str, Enum):
    """Категории предметов в игре."""
    WEAPON = "weapon"          # Оружие
    ARMOR = "armor"            # Экипировка / Броня
    CONSUMABLE = "consumable"  # Расходники (еда, аптечки, стимуляторы)
    QUEST = "quest"            # Квестовые / Сюжетные предметы
    MISC = "misc"              # Хлам / Материалы для крафта


class Rarity(str, Enum):
    """Редкость предметов."""
    COMMON = "common"          # Обычный
    UNCOMMON = "uncommon"      # Необычный
    RARE = "rare"              # Редкий
    EPIC = "epic"              # Эпический
    LEGENDARY = "legendary"    # Легендарный


@dataclass
class Item:
    """
    Чистая доменная модель предмета (Domain Entity).
    Содержит базовую логику использования предметов и расчета их эффектов.
    """
    id: int
    code: str                  # Уникальный текстовый идентификатор (напр., "health_pack_v1")
    name: str                  # Отображаемое название
    description: str           # Описание предмета
    item_type: ItemType
    rarity: Rarity = Rarity.COMMON
    
    # Экономика и свойства
    base_price: int = 0
    is_stackable: bool = False
    max_stack: int = 1
    
    # Характеристики боевые и восстановительные (хранятся в виде словаря параметров)
    # Пример: {"heal_hp": 30, "add_satiety": 20, "damage_min": 15, "damage_max": 25}
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    # Прочность (для оружия и брони)
    durability: Optional[int] = None
    max_durability: Optional[int] = None

    def is_broken(self) -> bool:
        """Проверяет, сломан ли предмет (для экипировки/оружия)."""
        if self.durability is None:
            return False
        return self.durability <= 0

    def apply_wear(self, amount: int = 1) -> None:
        """Уменьшает прочность предмета на указанное значение."""
        if self.durability is not None and self.durability > 0:
            self.durability = max(0, self.durability - amount)


@dataclass
class InventoryItem:
    """
    Чистая доменная модель слота инвентаря конкретного персонажа.
    Указывает количество предметов в стеке и текущее состояние.
    """
    id: int
    character_id: int
    item: Item
    quantity: int = 1
    is_equipped: bool = False

    def can_add(self, amount: int) -> bool:
        """Проверяет, можно ли добавить указанное количество в этот стек."""
        if not self.item.is_stackable:
            return False
        return (self.quantity + amount) <= self.item.max_stack

    def add_quantity(self, amount: int) -> int:
        """
        Добавляет предмет в стек. Возвращает остаток, который не поместился.
        """
        if not self.item.is_stackable:
            return amount

        available_space = self.item.max_stack - self.quantity
        to_add = min(available_space, amount)
        self.quantity += to_add
        return amount - to_add

    def remove_quantity(self, amount: int) -> bool:
        """
        Уменьшает количество предметов в слоте.
        Возвращает True, если предметов было достаточно и операция выполнена.
        """
        if amount <= 0 or self.quantity < amount:
            return False
        
        self.quantity -= amount
        return True
        