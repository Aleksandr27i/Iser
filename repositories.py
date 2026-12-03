"""
iser/modules/ranking/repositories.py — Репозитории для модуля ranking.

Реализует асинхронный доступ к рейтинговым таблицам и записям участников
через SQLAlchemy 2.0 (asyncpg) с использованием паттерна Repository.
"""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from iser.modules.ranking.models import LeaderboardModel, RankingEntryModel


class RankingRepository:
    """Репозиторий для управления лидербордами и позициями участников в базе данных."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_leaderboard_by_id(self, leaderboard_id: int) -> Optional[LeaderboardModel]:
        """Получает рейтинговую таблицу по её уникальному ID."""
        stmt = select(LeaderboardModel).where(LeaderboardModel.id == leaderboard_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_leaderboard_by_code(self, code: str) -> Optional[LeaderboardModel]:
        """Получает рейтинговую таблицу по её уникальному коду."""
        stmt = select(LeaderboardModel).where(LeaderboardModel.code == code)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_leaderboards(self) -> List[LeaderboardModel]:
        """Возвращает все активные рейтинговые таблицы."""
        stmt = (
            select(LeaderboardModel)
            .where(LeaderboardModel.is_active == True)
            .order_by(LeaderboardModel.id.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_leaderboard(self, leaderboard: LeaderboardModel) -> LeaderboardModel:
        """Создает новую рейтинговую таблицу."""
        self.session.add(leaderboard)
        await self.session.flush()
        await self.session.refresh(leaderboard)
        return leaderboard

    async def get_entry_by_subject(
        self, leaderboard_id: int, subject_type: str, subject_id: int
    ) -> Optional[RankingEntryModel]:
        """Находит запись конкретного участника в заданном лидерборде."""
        stmt = select(RankingEntryModel).where(
            RankingEntryModel.leaderboard_id == leaderboard_id,
            RankingEntryModel.subject_type == subject_type,
            RankingEntryModel.subject_id == subject_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_entries_for_leaderboard(
        self, leaderboard_id: int, limit: int = 50
    ) -> List[RankingEntryModel]:
        """Возвращает записи лидерборда, отсортированные по позиции в рейтинге."""
        stmt = (
            select(RankingEntryModel)
            .where(RankingEntryModel.leaderboard_id == leaderboard_id)
            .order_by(RankingEntryModel.rank_position.asc(), RankingEntryModel.id.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_entries_for_leaderboard(
        self, leaderboard_id: int
    ) -> List[RankingEntryModel]:
        """Возвращает все записи лидерборда для пересчета позиций."""
        stmt = select(RankingEntryModel).where(
            RankingEntryModel.leaderboard_id == leaderboard_id
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_entry(self, entry: RankingEntryModel) -> RankingEntryModel:
        """Создает новую запись участника в рейтинговой таблице."""
        self.session.add(entry)
        await self.session.flush()
        await self.session.refresh(entry)
        return entry

    async def save_entry(self, entry: RankingEntryModel) -> RankingEntryModel:
        """Сохраняет изменения очков или позиции участника."""
        await self.session.flush()
        await self.session.refresh(entry)
        return entry
        