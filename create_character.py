"""
application/commands/create_character.py — Use Case создания персонажа в ISER.
Реализует команду и хендлер для инициализации нового игрока и первичного сохранения в БД.
"""

from dataclasses import dataclass
from typing import Optional

from domain.entities.character import Character
from domain.enums.life_paths import LifePath
from domain.enums.health_status import HealthStatus
from domain.value_objects.money import Money
from domain.value_objects.coordinates import Coordinates
from domain.value_objects.skills import CharacterSkills
from domain.events.character_events import CharacterCreatedEvent
from domain.interfaces.repositories.character_repository import ICharacterRepository


@dataclass(frozen=True, slots=True)
class CreateCharacterCommand:
    """DTO команды для создания нового персонажа."""
    user_id: int
    name: str
    life_path: LifePath
    gender: str = "male"


class CreateCharacterHandler:
    """
    Обработчик команды создания персонажа (Use Case).
    Оркестрирует создание сущности, приведение стартовых бонусов и передачу в репозиторий.
    """

    def __init__(self, character_repo: ICharacterRepository) -> None:
        self._character_repo = character_repo

    async def execute(self, command: CreateCharacterCommand) -> Character:
        """
        Выполняет сценарий создания персонажа.
        
        Raises:
            ValueError: Если у пользователя уже есть живой персонаж или имя недействительно.
        """
        # 1. Проверка на наличие уже существующего живого персонажа
        existing_character = await self._character_repo.get_alive_by_user_id(command.user_id)
        if existing_character is not None:
            raise ValueError(f"Пользователь {command.user_id} уже имеет активного персонажа.")

        # 2. Валидация имени
        name = command.name.strip()
        if len(name) < 2 or len(name) > 32:
            raise ValueError("Имя персонажа должно содержать от 2 до 32 символов.")

        # 3. Извлечение стартовых бонусов жизненного пути
        bonuses = command.life_path.get_starting_bonuses()
        starting_cash = bonuses.get("starting_cash", 1000)
        starting_bank = bonuses.get("starting_bank", 0)
        health_bonus = bonuses.get("health_bonus", 0)

        base_health = 100 + health_bonus
        initial_money = Money(cash=starting_cash, bank=starting_bank)
        initial_coords = Coordinates(x=0, y=0, zone_id=1)
        initial_skills = CharacterSkills()

        # 4. Сборка доменной сущности Character
        new_character = Character(
            id=None,  # Будет присвоен репозиторием / БД
            user_id=command.user_id,
            name=name,
            life_path=command.life_path,
            health=base_health,
            max_health=base_health,
            health_status=HealthStatus.HEALTHY,
            money=initial_money,
            coordinates=initial_coords,
            skills=initial_skills,
            level=1,
            experience=0,
            is_alive=True,
        )

        # 5. Сохранение в инфраструктурный репозиторий
        created_character = await self._character_repo.create(new_character)

        # 6. Фиксация доменного события
        event = CharacterCreatedEvent(
            character_id=created_character.id,
            user_id=created_character.user_id,
            name=created_character.name,
            life_path=created_character.life_path.value,
        )
        # Примечание: Инициация Event Bus производится в зависимости от архитектуры приложения

        return created_character
        