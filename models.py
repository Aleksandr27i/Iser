"""
iser/modules/ranking/models.py — SQLAlchemy модели для модуля ranking.

Определяет структуры данных для рейтинговых таблиц (лидербордов)
и записей участников (персонажей или организаций) с очками и позициями.
"""

from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    BigInteger,
    String,
    Integer,
    Numeric,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from iser.database.base import Base


class LeaderboardModel(Base):
    """Модель рейтинговой таблицы или сезонного лидерборда в системе ISER."""

    __tablename__ = "leaderboards"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    category: Mapped[str] = mapped_column(
        String(40), index=True, nullable=False
    )  # wealth, level, reputation, quests, organization_treasury
    season: Mapped[str] = mapped_column(
        String(40), default="season_1", nullable=False
    )
    sort_order: Mapped[str] = mapped_column(
        String(10), default="desc", nullable=False
    )  # asc, desc
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return (
            f"<Leaderboard(id={self.id}, code='{self.code}', name='{self.name}', "
            f"category='{self.category}', season='{self.season}')>"
        )


class RankingEntryModel(Base):
    """Модель записи персонажа или организации в рейтинговой таблице."""

    __tablename__ = "ranking_entries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    leaderboard_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("leaderboards.id", ondelete="CASCADE"), index=True, nullable=False
    )
    subject_type: Mapped[str] = mapped_column(
        String(30), index=True, default="character", nullable=False
    )  # character, organization
    subject_id: Mapped[int] = mapped_column(
        BigInteger, index=True, nullable=False
    )
    score: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    rank_position: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("rank_position >= 1", name="check_ranking_entry_position_positive"),
        default=1,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("leaderboard_id", "subject_type", "subject_id", name="uq_leaderboard_subject"),
    )

    def __repr__(self) -> str:
        return (
            f"<RankingEntry(id={self.id}, lb_id={self.leaderboard_id}, "
            f"subject='{self.subject_type}:{self.subject_id}', score={self.score}, pos={self.rank_position})>"
        )
        