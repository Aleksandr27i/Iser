"""
iser/modules/quests/router.py — Telegram / API роутеры для модуля quests.

Обрабатывает запросы на просмотр каталога квестов, активных заданий игрока,
принятие квеста, обновление прогресса и получение наград.
"""

from decimal import Decimal
from typing import List
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/quests", tags=["Quests & Contracts"])


class AcceptQuestRequest(BaseModel):
    """Схема запроса на принятие квеста персонажем."""
    character_id: int = Field(..., gt=0, description="ID персонажа")
    quest_id: int = Field(..., gt=0, description="ID квеста")
    character_level: int = Field(1, ge=1, description="Текущий уровень персонажа")


class UpdateProgressRequest(BaseModel):
    """Схема запроса на обновление прогресса выполнения квеста."""
    character_id: int = Field(..., gt=0, description="ID персонажа")
    quest_id: int = Field(..., gt=0, description="ID квеста")
    step: int = Field(1, gt=0, description="Величина приращения прогресса")


class ClaimRewardRequest(BaseModel):
    """Схема запроса на получение награды за квест."""
    character_id: int = Field(..., gt=0, description="ID персонажа")
    quest_id: int = Field(..., gt=0, description="ID квеста")


class QuestResponse(BaseModel):
    """Схема ответа с параметрами квеста."""
    id: int
    code: str
    title: str
    description: str
    quest_type: str
    min_level: int
    target_count: int
    reward_money: Decimal
    reward_xp: int
    reward_reputation: int
    is_repeatable: bool
    is_active: bool

    class Config:
        from_attributes = True


class CharacterQuestResponse(BaseModel):
    """Схема ответа с прогрессом персонажа по квесту."""
    id: int
    character_id: int
    quest_id: int
    status: str
    progress_count: int
    reward_claimed: bool

    class Config:
        from_attributes = True


@router.get("/", response_model=List[QuestResponse], summary="Каталог квестов")
async def get_quests_catalog():
    """Возвращает доступные сюжетные, ежедневные и контрактные задания ISER."""
    return [
        {
            "id": 1,
            "code": "first_steps_iser",
            "title": "Первые шаги в ISER",
            "description": "Откройте профиль персонажа, проверьте баланс и выполните первый заказ.",
            "quest_type": "story",
            "min_level": 1,
            "target_count": 3,
            "reward_money": Decimal("1500.00"),
            "reward_xp": 250,
            "reward_reputation": 10,
            "is_repeatable": False,
            "is_active": True,
        },
        {
            "id": 2,
            "code": "daily_courier",
            "title": "Ежедневный курьер",
            "description": "Доставьте 5 посылок по районам города за текущий цикл.",
            "quest_type": "daily",
            "min_level": 1,
            "target_count": 5,
            "reward_money": Decimal("2200.00"),
            "reward_xp": 180,
            "reward_reputation": 15,
            "is_repeatable": True,
            "is_active": True,
        },
    ]


@router.get(
    "/character/{character_id}",
    response_model=List[CharacterQuestResponse],
    summary="Квесты персонажа",
)
async def get_character_quests(character_id: int):
    """Возвращает список взятых и выполненных заданий персонажа."""
    return [
        {
            "id": 1,
            "character_id": character_id,
            "quest_id": 1,
            "status": "in_progress",
            "progress_count": 1,
            "reward_claimed": False,
        }
    ]


@router.post("/accept", response_model=CharacterQuestResponse, summary="Принять квест")
async def accept_quest(payload: AcceptQuestRequest):
    """Начинает выполнение выбранного задания для персонажа."""
    return {
        "id": 2,
        "character_id": payload.character_id,
        "quest_id": payload.quest_id,
        "status": "in_progress",
        "progress_count": 0,
        "reward_claimed": False,
    }


@router.post(
    "/progress", response_model=CharacterQuestResponse, summary="Обновить прогресс квеста"
)
async def update_quest_progress(payload: UpdateProgressRequest):
    """Увеличивает счетчик прогресса квеста."""
    if payload.step <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Шаг прогресса должен быть больше нуля.",
        )
    return {
        "id": 2,
        "character_id": payload.character_id,
        "quest_id": payload.quest_id,
        "status": "in_progress",
        "progress_count": payload.step,
        "reward_claimed": False,
    }


@router.post("/claim", summary="Забрать награду за квест")
async def claim_quest_reward(payload: ClaimRewardRequest):
    """Выдает награду за завершенный квест."""
    return {
        "success": True,
        "character_id": payload.character_id,
        "quest_id": payload.quest_id,
        "reward_money": "1500.00",
        "reward_xp": 250,
        "reward_reputation": 10,
        "message": "Награда за квест успешно получена.",
    }
    