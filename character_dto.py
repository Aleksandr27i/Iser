"""
application/dto/character_dto.py — Data Transfer Objects (DTO) для персонажей ISER.
Определяет контракты входящих и исходящих данных для Bot UI и Mini App API.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass(frozen=True, slots=True)
class CharacterCreateDTO:
    """Входящий DTO для регистрации нового персонажа."""
    user_id: int
    name: str
    life_path: str
    gender: str = "unspecified"


@dataclass(frozen=True, slots=True)
class CoordinatesDTO:
    """DTO координат персонажа на карте мира."""
    x: int
    y: int
    zone_id: str
    zone_name: Optional[str] = None


@dataclass(frozen=True, slots=True)
class CharacterProfileDTO:
    """Полный DTO профиля персонажа (для карточки в боте и главного экрана Mini App)."""
    id: int
    user_id: int
    name: str
    life_path: str
    level: int
    experience: int
    next_level_exp: int
    health: int
    max_health: int
    stamina: int
    max_stamina: int
    health_status: str
    age_years: int
    cash: int
    bank: int
    coordinates: CoordinatesDTO
    is_alive: bool
    created_at: Optional[datetime] = None


@dataclass(frozen=True, slots=True)
class CharacterSummaryDTO:
    """Облегченный DTO персонажа для списков, чатов, кланов и быстрых упоминаний."""
    id: int
    user_id: int
    name: str
    life_path: str
    level: int
    is_alive: bool


@dataclass(frozen=True, slots=True)
class LeaderboardEntryDTO:
    """DTO одной строки в рейтинговой таблице лидеров."""
    rank: int
    character_id: int
    name: str
    life_path: str
    level: int
    score: int
    metric_label: str = field(default="Уровень")
    