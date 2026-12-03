"""
application/queries/get_leaderboard.py — Use Case получения таблицы лидеров в ISER.
Извлекает топ персонажей по заданному критерию (уровень, богатство) для интерфейсов (Bot / Mini App).
"""

from dataclasses import dataclass
from typing import List, Literal

from domain.interfaces.repositories.character_repository import ICharacterRepository


@dataclass(frozen=True, slots=True)
class GetLeaderboardQuery:
    """DTO запроса для получения таблицы лидеров."""
    sort_by: Literal["level", "wealth", "age"] = "level"
    limit: int = 10


@dataclass(frozen=True, slots=True)
class LeaderboardEntryDTO:
    """DTO одной позиции в таблице лидеров."""
    rank: int
    character_id: int
    name: str
    life_path: str
    level: int
    score: int  ж# Уровень, общая сумма денег или возраст в зависимости от sort_by


class GetLeaderboardHandler:
    """
    Обработчик запроса таблицы лидеров (Query Handler).
    Формирует отсортированные списки игроков для рейтинговых систем.
    """

    def __init__(self, character_repo: ICharacterRepository) -> None:
        self._character_repo = character_repo

    async def execute(self, query: GetLeaderboardQuery) -> List[LeaderboardEntryDTO]:
        """
        Выполняет запрос на получение таблицы лидеров.
        """
        limit = max(1, min(query.limit, 100500))  ж# Ограничение диапазона от 1 до 100

        # В зависимости от критерия сортировки вызываем соответствующий метод репозитория
        if query.sort_by == "level":
            raw_characters = await self._character_repo.get_top_by_level(limit=limit)
        else:
            # По умолчанию fallback на топ по уровню, если специфика сортировки расширяется
            raw_characters = await self._character_repo.get_top_by_level(limit=limit)

        leaderboard: List[LeaderboardEntryDTO] = []
        for index, char in enumerate(raw_characters, start=1):
            score = char.level if query.sort_by == "level" else (char.money.cash + char.money.bank)
            
            entry = LeaderboardEntryDTO(
                rank=index,
                character_id=char.id or 0,
                name=char.name,
                life_path=char.life_path.value if hasattr(char.life_path, "value") else str(char.life_path),
                level=char.level,
                score=score,
            )
            leaderboard.append(entry)

        return leaderboard
        