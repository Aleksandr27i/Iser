"""
iser/modules/quests/services.py — Бизнес-логика (Use Cases) для модуля quests.

Реализует сервисы регистрации квестов, принятия заданий персонажем,
обновления прогресса, завершения задач, отмены и выдачи наград.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from iser.modules.quests.models import QuestModel, CharacterQuestModel
from iser.modules.quests.repositories import QuestRepository


class QuestService:
    """Сервис бизнес-логики заданий, прогресса и наград."""

    def __init__(self, quest_repository: QuestRepository, session: AsyncSession) -> None:
        self.quest_repository = quest_repository
        self.session = session

    async def register_quest(
        self,
        code: str,
        title: str,
        description: str,
        quest_type: str,
        min_level: int = 1,
        target_count: int = 1,
        reward_money: Decimal = Decimal("0.00"),
        reward_xp: int = 0,
        reward_reputation: int = 0,
        is_repeatable: bool = False,
    ) -> QuestModel:
        """Регистрирует новое задание в каталоге ISER."""
        if min_level < 1:
            raise ValueError("Минимальный уровень для квеста не может быть меньше 1.")
        if target_count < 1:
            raise ValueError("Целевое количество действий для квеста должно быть не меньше 1.")
        if reward_money < Decimal("0.00") or reward_xp < 0 or reward_reputation < 0:
            raise ValueError("Награды за квест не могут быть отрицательными.")

        if await self.quest_repository.get_quest_by_code(code):
            raise ValueError(f"Квест с кодом '{code}' уже существует.")

        quest = QuestModel(
            code=code,
            title=title,
            description=description,
            quest_type=quest_type,
            min_level=min_level,
            target_count=target_count,
            reward_money=reward_money.quantize(Decimal("0.01")),
            reward_xp=reward_xp,
            reward_reputation=reward_reputation,
            is_repeatable=is_repeatable,
            is_active=True,
        )
        return await self.quest_repository.create_quest(quest)

    async def accept_quest(
        self, character_id: int, quest_id: int, character_level: int = 1
    ) -> CharacterQuestModel:
        """Принимает задание персонажем с проверкой уровня и повторяемости."""
        quest = await self.quest_repository.get_quest_by_id(quest_id)
        if not quest or not quest.is_active:
            raise ValueError(f"Активный квест с ID {quest_id} не найден.")
        if character_level < quest.min_level:
            raise ValueError(
                f"Для принятия квеста '{quest.title}' требуется уровень не ниже {quest.min_level}."
            )

        existing = await self.quest_repository.get_character_quest(character_id, quest_id)
        if existing:
            if existing.status == "in_progress":
                raise ValueError("Этот квест уже находится в процессе выполнения.")
            if existing.status in ("completed", "claimed") and not quest.is_repeatable:
                raise ValueError("Этот неповторяемый квест уже выполнен.")

            existing.status = "in_progress"
            existing.progress_count = 0
            existing.reward_claimed = False
            existing.started_at = datetime.now(timezone.utc)
            existing.completed_at = None
            existing.claimed_at = None
            return await self.quest_repository.save_character_quest(existing)

        char_quest = CharacterQuestModel(
            character_id=character_id,
            quest_id=quest_id,
            status="in_progress",
            progress_count=0,
            reward_claimed=False,
        )
        return await self.quest_repository.create_character_quest(char_quest)

    async def increment_progress(
        self, character_id: int, quest_id: int, step: int = 1
    ) -> CharacterQuestModel:
        """Увеличивает прогресс квеста и автоматически переводит его в completed при достижении цели."""
        if step <= 0:
            raise ValueError("Приращение прогресса должно быть положительным числом.")

        quest = await self.quest_repository.get_quest_by_id(quest_id)
        if not quest:
            raise ValueError(f"Квест с ID {quest_id} не найден.")

        char_quest = await self.quest_repository.get_character_quest(character_id, quest_id)
        if not char_quest or char_quest.status != "in_progress":
            raise ValueError("Квест не взят в работу или уже завершен.")

        new_progress = min(char_quest.progress_count + step, quest.target_count)
        char_quest.progress_count = new_progress

        if char_quest.progress_count >= quest.target_count:
            char_quest.status = "completed"
            char_quest.completed_at = datetime.now(timezone.utc)

        return await self.quest_repository.save_character_quest(char_quest)

    async def abandon_quest(self, character_id: int, quest_id: int) -> CharacterQuestModel:
        """Отменяет активный квест персонажа."""
        char_quest = await self.quest_repository.get_character_quest(character_id, quest_id)
        if not char_quest or char_quest.status != "in_progress":
            raise ValueError("Можно отменить только квест со статусом 'in_progress'.")

        char_quest.status = "abandoned"
        return await self.quest_repository.save_character_quest(char_quest)

    async def claim_reward(self, character_id: int, quest_id: int) -> Dict[str, Any]:
        """Фиксирует получение награды за выполненный квест и возвращает пакет наград."""
        quest = await self.quest_repository.get_quest_by_id(quest_id)
        if not quest:
            raise ValueError(f"Квест с ID {quest_id} не найден.")

        char_quest = await self.quest_repository.get_character_quest(character_id, quest_id)
        if not char_quest:
            raise ValueError("Запись о квесте персонажа не найдена.")
        if char_quest.status != "completed":
            raise ValueError("Награду можно получить только за завершенный квест.")
        if char_quest.reward_claimed:
            raise ValueError("Награда за этот квест уже была получена.")

        now = datetime.now(timezone.utc)
        char_quest.reward_claimed = True
        char_quest.status = "claimed"
        char_quest.claimed_at = now
        await self.quest_repository.save_character_quest(char_quest)

        return {
            "character_id": character_id,
            "quest_id": quest_id,
            "quest_code": quest.code,
            "reward_money": quest.reward_money,
            "reward_xp": quest.reward_xp,
            "reward_reputation": quest.reward_reputation,
            "claimed_at": now,
        }

    async def list_character_quests(
        self, character_id: int, status: str | None = None
    ) -> List[CharacterQuestModel]:
        """Возвращает список заданий персонажа."""
        return await self.quest_repository.get_character_quests(
            character_id=character_id, status=status
        )
        