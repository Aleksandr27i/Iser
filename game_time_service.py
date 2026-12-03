"""
application/services/game_time_service.py — Прикладной сервис управления игровым временем ISER.
Связывает реальное время с игровой шкалой (дни, годы, циклы старения).
"""

from datetime import datetime, timezone
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GameTimeDTO:
    """DTO текущего игрового времени."""
    real_timestamp: float
    game_day: int
    game_year: int
    season: str
    is_night: bool


class GameTimeService:
    """
    Прикладной сервис для расчёта и конвертации игрового времени.
    Масштаб: условно 1 реальный час = 1 игровой день (или настраиваемый коэффициент).
    """

    def __init__(self, time_scale_factor: float = 24.0) -> None:
        """
        :param time_scale_factor: Коэффициент ускорения. 
                                  Например, 24.0 означает, что 1 реальная секунда равна 24 секундам игры 
                                  (1 реальный час = 24 игровых часа / 1 игровой день).
        """
        self._time_scale_factor = time_scale_factor
        # Базовая точка отсчета игрового мира (например, старт проекта)
        self._epoch_real = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc).timestamp()

    def get_current_game_time(self) -> GameTimeDTO:
        """
        Рассчитывает текущие игровые сутки, год и сезон на основе реального времени.
        """
        now_real = datetime.now(timezone.utc).timestamp()
        real_seconds_passed = max(0.0, now_real - self._epoch_real)

        # Прошедшие игровые секунды с учетом масштаба
        game_seconds_passed = real_seconds_passed * self._time_scale_factor

        # 1 игровой день = 86400 секунд
        total_game_days = int(game_seconds_passed // 86400)
        
        # Внутри суток (0 - 86400)
        seconds_today = game_seconds_passed % 86400
        current_hour = int(seconds_today // 3600)

        # Ночное время (с 22:00 до 06:00)
        is_night = current_hour >= 22 or current_hour < 6

        # Расчет лет (365 дней = 1 игровой год)
        game_year = 2026 + (total_game_days // 365)
        day_of_year = total_game_days % 365

        # Определение сезона
        season = self._get_season_by_day(day_of_year)

        return GameTimeDTO(
            real_timestamp=now_real,
            game_day=total_game_days + 1,
            game_year=game_year,
            season=season,
            is_night=is_night,
        )

    def _get_season_by_day(self, day_of_year: int) -> str:
        """Возвращает название текущего игрового сезона по дню года."""
        if 0 <= day_of_year < 90:
            return "Весна"
        elif 90 <= day_of_year < 180:
            return "Лето"
        elif 180 <= day_of_year < 270:
            return "Осень"
        else:
            return "Зима"
            