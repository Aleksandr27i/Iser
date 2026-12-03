"""
iser/modules/ranking/__init__.py — Инициализационный файл модуля ranking.

Управляет рейтингами, лидербордами и сезонными таблицами лидеров в ISER:
регистрация рейтинговых категорий, обновление очков персонажей или организаций,
расчет позиций и получение топ-списков.
"""

from iser.modules.ranking.models import LeaderboardModel, RankingEntryModel
from iser.modules.ranking.repositories import RankingRepository
from iser.modules.ranking.services import RankingService
from iser.modules.ranking.router import router as ranking_router
from iser.modules.ranking.schemas import (
    LeaderboardSchema,
    RankingEntrySchema,
    CreateLeaderboardSchema,
    SubmitScoreSchema,
)

__all__ = [
    "LeaderboardModel",
    "RankingEntryModel",
    "RankingRepository",
    "RankingService",
    "ranking_router",
    "LeaderboardSchema",
    "RankingEntrySchema",
    "CreateLeaderboardSchema",
    "SubmitScoreSchema",
]
