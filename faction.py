"""
domain/entities/faction.py — Доменная сущность фракции и иерархии в ISER.
Описывает структуру группировок, казну, уровень влияния, дипломатические 
статусы и роли участников (Member/Rank).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict


class FactionType(str, Enum):
    """Типы/категории фракций в мире игры."""
    CRIMINAL = "criminal"        # Криминальный синдикат / Банда
    CORPORATE = "corporate"      # Мегакорпорация
    GOVERNMENT = "government"    # Государственный аппарат / Полиция
    NEUTRAL = "neutral"          # Торгаши / Независимые гильдии


class RelationStatus(str, Enum):
    """Дипломатический статус между фракциями."""
    ALLIED = "allied"            # Альянс
    NEUTRAL = "neutral"          # Нейтралитет
    HOSTILE = "hostile"          # Вражда / Война
    WAR = "war"                  # Активная фаза боевых действий


@dataclass
class FactionRank:
    """Чистая модель ранга внутри фракции."""
    level: int                   # Порядковый номер ранга (1..10)
    name: str                    # Название ранга (например, "Новичок", "Капитан", "Босс")
    paycheck: int = 0            # Ежедневное жалование / зарплата
    can_invite: bool = False     # Право принимать новых участников
    can_kick: bool = False       # Право исключать участников
    can_withdraw: bool = False   # Допуск к казне фракции


@dataclass
class Faction:
    """
    Чистая доменная модель фракции (Domain Entity).
    Содержит логику управления ресурсами, уровнями влияния и дипломатией.
    """
    id: int
    name: str                    # Название фракции
    code: str                    # Уникальный буквенный тег (напр., "CARTEL")
    description: str             # Описание и история
    faction_type: FactionType
    
    leader_id: int               # Character ID лидера фракции
    treasury: int = 0            # Казна фракции (в игровой валюте)
    reputation: int = 0          # Очки общего влияния / репутации фракции
    max_members: int = 50        # Лимит участников
    
    # Динамический список рангов и дипломатических статусов
    ranks: Dict[int, FactionRank] = field(default_factory=dict)
    relations: Dict[int, RelationStatus] = field(default_factory=dict)  # faction_id -> status

    def deposit_treasury(self, amount: int) -> None:
        """Пополняет казну фракции."""
        if amount > 0:
            self.treasury += amount

    def withdraw_treasury(self, amount: int) -> bool:
        """Списывает средства из казны фракции при их достаточности."""
        if amount <= 0 or self.treasury < amount:
            return False
        self.treasury -= amount
        return True

    def get_rank(self, rank_level: int) -> Optional[FactionRank]:
        """Возвращает ранг фракции по его уровню."""
        return self.ranks.get(rank_level)

    def set_relation(self, target_faction_id: int, status: RelationStatus) -> None:
        """Устанавливает дипломатические отношения с другой фракцией."""
        if target_faction_id != self.id:
            self.relations[target_faction_id] = status


@dataclass
class FactionMember:
    """
    Чистая доменная модель участника фракции.
    Связывает конкретного персонажа с его рангом и стажем в фракции.
    """
    character_id: int
    faction_id: int
    rank_level: int = 1
    contributed_capital: int = 0 # Сумма внесенных средств в казну
    joined_at: Optional[str] = None

    def promote(self, max_available_rank: int) -> bool:
        """Повышает ранг участника, если не достигнут максимум."""
        if self.rank_level < max_available_rank:
            self.rank_level += 1
            return True
        return False

    def demote(self) -> bool:
        """Понижает ранг участника до минимального первого уровня."""
        if self.rank_level > 1:
            self.rank_level -= 1
            return True
        return False
        