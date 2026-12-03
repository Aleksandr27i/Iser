"""
application/queries/get_profile.py — Use Case получения профиля персонажа (CQRS Read Side).
Извлекает данные персонажа из репозитория и формирует DTO для отображения в UI (Bot / Mini App).
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any

from domain.interfaces.repositories.character_repository import ICharacterRepository


@dataclass(frozen=True, slots=True)
class GetProfileQuery:
    """DTO запроса для получения профиля персонажа по ID персонажа или Telegram User ID."""
    character_id: Optional[int] = None
    user_id: Optional[int] = None


@dataclass(frozen=True, slots=True)
class CharacterProfileResponseDTO:
    """DTO ответа с полными данными профиля персонажа."""
    id: int
    user_id: int
    name: str
    life_path: str
    level: int
    experience: int
    health: int
    max_health: int
    health_status: str
    cash: int
    bank: int
    coordinates: Dict[str, Any]
    is_alive: bool
    age_years: int


class GetProfileHandler:
    """
    Обработчик запроса профиля персонажа (Query Handler).
    Изолирует логику чтения от изменения состояния, оптимизируя выдачу данных для интерфейсов.
    """

    def __init__(self, character_repo: ICharacterRepository) -> None:
        self._character_repo = character_repo

    async def execute(self, query: GetProfileQuery) -> CharacterProfileResponseDTO:
        """
        Выполняет запрос на получение профиля персонажа.

        Raises:
            ValueError: Если не указаны параметры поиска или персонаж не найден.
        """
        if query.character_id is not None:
            character = await self._character_repo.get_by_id(query.character_id)
        elif query.user_id is not None:
            character = await self._character_repo.get_by_id_or_user_id(None, query.user_id) if hasattr(self._character_repo, "get_by_id_or_user_id") else await self._character_repo.get_alive_by_user_id(query.user_id)
        else:
            raise ValueError("Необходимо указать character_id или user_id для получения профиля.")

        if character is None:
            raise ValueError("Персонаж не найден в базе данных.")

        # Формирование структурированного DTO ответа
        return CharacterProfileResponseDTO(
            id=character.id,
            user_id=character.user_id,
            name=character.name,
            life_path=character.life_path.value if hasattr(character.life_path, "value") else str(character.life_path),
            level=character.level,
            experience=character.experience,
            health=character.health,
            max_health=character.max_health,
            health_status=character.health_status.value if hasattr(character.health_status, "value") else str(character.health_status),
            cash=character.money.cash,
            bank=character.money.bank,
            coordinates={
                "x": character.coordinates.x,
                "y": character.coordinates.y,
                "zone_id": character.coordinates.zone_id,
            },
            is_alive=character.is_alive,
            age_years=getattr(character, "age_years", 25),
        )
        