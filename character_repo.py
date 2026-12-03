"""
domain/interfaces/character_repository.py — Интерфейс репозитория персонажей в ISER.
Определяет контракт для работы с данными персонажа в слое Infrastructure.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Sequence
from domain.entities.character import Character


class ICharacterRepository(ABC):
    """
    Абстрактный интерфейс портов репозитория персонажей.
    Все методы возвращают или принимают доменные сущности `Character`.
    """

    @abstractmethod
    async def get_by_id(self, character_id: int) -> Optional[Character]:
        """Возвращает персонажа по его первичному ID."""
        pass

    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> Optional[Character]:
        """Возвращает активного персонажа по Telegram User ID."""
        pass

    @abstractmethod
    async def get_alive_by_user_id(self, user_id: int) -> Optional[Character]:
        """Возвращает живого персонажа пользователя (не подвергнутого permadeath)."""
        pass

    @abstractmethod
    async def create(self, character: Character) -> Character:
        """Сохраняет нового персонажа в хранилище."""
        pass

    @abstractmethod
    async def update(self, character: Character) -> Character:
        """Обновляет состояние существующего персонажа."""
        pass

    @abstractmethod
    async def delete_or_archive(self, character_id: int) -> bool:
        """Архивирует или помечает персонажа как погибшего (Permadeath)."""
        pass

    @abstractmethod
    async def get_top_by_level(self, limit: int = 10) -> Sequence[Character]:
        """Возвращает список лидеров по уровню персонажа."""
        pass

    @abstractmethod
    async def get_by_faction(self, faction_id: int, limit: int = 50) -> Sequence[Character]:
        """Возвращает список персонажей, состоящих в конкретной фракции."""
        pass
        