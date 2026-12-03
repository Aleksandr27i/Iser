"""
iser/modules/quests/schemas.py — Pydantic схемы для модуля quests.

Определяет схемы валидации и сериализации данных для каталога квестов,
прогресса персонажа и запросов на принятие, обновление и получение наград.
"""

from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, condecimal


class QuestSchema(BaseModel):
    """Схема данных квеста из каталога."""
    id: int = Field(..., description="Уникальный ID квеста")
    code: str = Field(..., description="Кодовый идентификатор квеста")
    title: str = Field(..., description="Название задания")
    description: str = Field(..., description="Описание условий задания")
    quest_type: str = Field(..., description="Тип квеста (story, daily, contract, faction, world)")
    min_level: int = Field(..., ge=1, description="Минимальный уровень персонажа")
    target_count: int = Field(..., ge=1, description="Требуемое количество целевых действий")
    reward_money: condecimal(ge=Decimal("0")) = Field(..., description="Денежная награда")
    reward_xp: int = Field(..., ge=0, description="Награда опытом (XP)")
    reward_reputation: int = Field(..., ge=0, description="Награда очками репутации")
    is_repeatable: bool = Field(..., description="Повторяемый ли квест")
    is_active: bool = Field(..., description="Активен ли квест")
    created_at: datetime = Field(..., description="Дата добавления квеста")

    class Config:
        from_attributes = True


class CharacterQuestSchema(BaseModel):
    """Схема данных прогресса персонажа по конкретному квесту."""
    id: int = Field(..., description="Уникальный ID записи прогресса")
    character_id: int = Field(..., description="ID персонажа")
    quest_id: int = Field(..., description="ID квеста")
    status: str = Field(..., description="Статус (in_progress, completed, claimed, abandoned)")
    progress_count: int = Field(..., ge=0, description="Текущий прогресс")
    reward_claimed: bool = Field(..., description="Получена ли награда")
    started_at: datetime = Field(..., description="Дата принятия квеста")
    completed_at: datetime | None = Field(None, description="Дата завершения квеста")
    claimed_at: datetime | None = Field(None, description="Дата получения награды")

    class Config:
        from_attributes = True


class RegisterQuestSchema(BaseModel):
    """Схема запроса на регистрацию нового квеста."""
    code: str = Field(..., min_length=2, max_length=64, description="Код квеста")
    title: str = Field(..., min_length=2, max_length=120, description="Название квеста")
    description: str = Field(..., min_length=2, max_length=600, description="Описание квеста")
    quest_type: str = Field(..., min_length=2, max_length=40, description="Тип квеста")
    min_level: int = Field(1, ge=1, description="Минимальный уровень")
    target_count: int = Field(1, ge=1, description="Целевое количество действий")
    reward_money: condecimal(ge=Decimal("0")) = Field(Decimal("0.00"), description="Награда в валюте")
    reward_xp: int = Field(0, ge=0, description="Награда XP")
    reward_reputation: int = Field(0, ge=0, description="Награда репутацией")
    is_repeatable: bool = Field(False, description="Повторяемость квеста")


class AcceptQuestSchema(BaseModel):
    """Схема запроса на принятие квеста."""
    character_id: int = Field(..., gt=0, description="ID персонажа")
    quest_id: int = Field(..., gt=0, description="ID квеста")
    character_level: int = Field(1, ge=1, description="Уровень персонажа")


class UpdateQuestProgressSchema(BaseModel):
    """Схема запроса на обновление прогресса квеста."""
    character_id: int = Field(..., gt=0, description="ID персонажа")
    quest_id: int = Field(..., gt=0, description="ID квеста")
    step: int = Field(1, gt=0, description="Приращение прогресса")


class ClaimQuestRewardSchema(BaseModel):
    """Схема запроса на получение награды за квест."""
    character_id: int = Field(..., gt=0, description="ID персонажа")
    quest_id: int = Field(..., gt=0, description="ID квеста")
    