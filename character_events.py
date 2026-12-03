"""
domain/events/character_events.py — Доменные события персонажа в ISER.
Содержит классы событий, отражающие изменение состояния персонажа.
"""

from dataclasses import dataclass
from typing import Optional
from domain.events.base import DomainEvent


@dataclass(frozen=True, slots=True)
class CharacterCreatedEvent(DomainEvent):
    """Событие, возникающее при успешном создании нового персонажа."""
    character_id: int
    user_id: int
    name: str
    life_path: str


@dataclass(frozen=True, slots=True)
class CharacterLeveledUpEvent(DomainEvent):
    """Событие, возникающее при повышении уровня персонажа."""
    character_id: int
    user_id: int
    old_level: int
    new_level: int


@dataclass(frozen=True, slots=True)
class CharacterDamagedEvent(DomainEvent):
    """Событие, возникающее при получении урона персонажем."""
    character_id: int
    user_id: int
    damage_taken: int
    remaining_health: int


@dataclass(frozen=True, slots=True)
class CharacterDiedEvent(DomainEvent):
    """
    Событие, возникающее при наступлении смерти персонажа (Permadeath).
    Инициализирует процесс очистки данных или блокировки действий персонажа.
    """
    character_id: int
    user_id: int
    character_name: str
    cause_of_death: str = "Неизвестно"
    