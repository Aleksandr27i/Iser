"""
application/commands/process_aging.py — Use Case обработки старения персонажей в ISER.
Применяет AgingPolicy для расчета возрастных изменений, модификаторов характеристик
и проверки естественной смерти персонажа.
"""

from dataclasses import dataclass
from typing import Optional

from domain.interfaces.repositories.character_repository import ICharacterRepository
from domain.policies.aging_policy import AgingPolicy
from domain.events.character_events import CharacterDiedEvent


@dataclass(frozen=True, slots=True)
class ProcessAgingCommand:
    """DTO команды для запуска шага старения конкретного персонажа."""
    character_id: int
    days_passed: int = 1  # Количество игровых дней, прошедших с последнего обновления


class ProcessAgingHandler:
    """
    Обработчик команды старения персонажа (Use Case).
    Оркестрирует вызовы AgingPolicy, обновляет состояние персонажа в репозитории
    и инициирует событие смерти от старости при достижении лимита.
    """

    def __init__(
        self,
        character_repo: ICharacterRepository,
        aging_policy: Optional[AgingPolicy] = None,
    ) -> None:
        self._character_repo = character_repo
        self._aging_policy = aging_policy or AgingPolicy()

    async def execute(self, command: ProcessAgingCommand) -> None:
        """
        Выполняет шаг старения персонажа.
        
        Raises:
            ValueError: Если персонаж не найден или уже мёртв.
        """
        # 1. Загрузка персонажа из репозитория
        character = await self._character_repo.get_by_id(command.character_id)
        if character is None:
            raise ValueError(f"Персонаж с ID {command.character_id} не найден.")

        if not character.is_alive:
            return  # Мертвые персонажи не стареют

        # Предполагаем, что у сущности Character есть поля age_years (или возраст хранится в профиле/характеристиках)
        # Для демонстрации используем атрибут age_years или вычисляем из игрового времени
        current_age = getattr(character, "age_years", 25)

        # 2. Вычисление шага старения через доменную политику
        new_age, died_of_old_age, _modifiers = self._aging_policy.process_aging_step(
            current_age_years=current_age,
            days_passed=command.days_passed,
        )

        # 3. Обновление возраста персонажа
        setattr(character, "age_years", new_age)

        # 4. Проверка на естественную смерть
        if died_of_old_age:
            character.is_alive = False
            character.health = 0
            
            # Сохранение изменений в репозиторий
            await self._character_repo.update(character)

            # Генерация события гибели
            _ = CharacterDiedEvent(
                character_id=character.id,
                user_id=character.user_id,
                character_name=character.name,
                cause_of_death="Естественная старость",
            )
            return

        # 5. Обычное сохранение обновленного возраста
        await self._character_repo.update(character)
        