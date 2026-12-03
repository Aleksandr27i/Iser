"""
core/game_time.py — Синхронизированный игровой календарь и менеджер времени мира ISER.
Реализует концепцию: 1 реальный месяц (30 дней) = 1 игровой год.
Обеспечивает точный пересчет UTC времени в игровое время, отслеживание сезонов,
возраста персонажей и публикацию событий смены игровых периодов.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Tuple, Dict, Any

from core.clock import ServerClock
from core.constants import (
    REAL_SECONDS_PER_GAME_YEAR,
    REAL_SECONDS_PER_GAME_MONTH,
    REAL_SECONDS_PER_GAME_DAY,
    REAL_SECONDS_PER_GAME_HOUR,
    STARTING_GAME_YEAR,
    STARTING_GAME_MONTH,
    STARTING_GAME_DAY,
)
from core.events import EventBus, GameEvent, EventType

logger = logging.getLogger("iser.core.game_time")


@dataclass(frozen=True)
class GameDate:
    """
    Неизменяемый объект представления даты и времени в игровом мире ISER.
    """
    year: int
    month: int       # 1 - 12
    day: int         # 1 - 30
    hour: int        # 0 - 23
    minute: int      # 0 - 59

    @property
    def season(self) -> str:
        """
        Возвращает текущий игровой сезон.
        """
        if self.month in (12, 1, 2):
            return "Зима"
        elif self.month in (3, 4, 5):
            return "Весна"
        elif self.month in (6, 7, 8):
            return "Лето"
        else:
            return "Осень"

    @property
    def month_name(self) -> str:
        """
        Возвращает название игрового месяца.
        """
        months = [
            "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
            "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
        ]
        return months[self.month - 1]

    def to_string(self) -> str:
        """
        Форматирует дату в красивую игроку строку: '15 Июля 2028 года, 14:00 (Лето)'
        """
        return f"{self.day} {self.month_name} {self.year} года, {self.hour:02d}:{self.minute:02d} ({self.season})"

    def to_dict(self) -> Dict[str, Any]:
        """
        Сериализует дату в словарь.
        """
        return {
            "year": self.year,
            "month": self.month,
            "day": self.day,
            "hour": self.hour,
            "minute": self.minute,
            "season": self.season,
            "formatted": self.to_string()
        }


class GameCalendar:
    """
    Чистый математический конвертер между реальным временем (UTC) 
    и синхронизированным игровым календарем ISER.
    """

    def __init__(self, world_start_time: Optional[datetime] = None) -> None:
        """
        :param world_start_time: Точка отсчета старта игрового мира в UTC. 
                                 Если не указано, используется фиксированная эпоха (2026-01-01 00:00:00 UTC).
        """
        if world_start_time is None:
            self.world_start_time = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        else:
            self.world_start_time = (
                world_start_time if world_start_time.tzinfo 
                else world_start_time.replace(tzinfo=timezone.utc)
            )

    def get_game_date(self, real_datetime: Optional[datetime] = None) -> GameDate:
        """
        Вычисляет текущую дату и время в игровом мире на основе реального времени.
        
        :param real_datetime: Реальная метка времени (по умолчанию ServerClock.now_utc()).
        :return: Объект GameDate.
        """
        current_real_time = real_datetime or ServerClock.now_utc()
        if current_real_time.tzinfo is None:
            current_real_time = current_real_time.replace(tzinfo=timezone.utc)

        # Вычисляем прошедшие секунды с момента запуска игрового мира
        elapsed_seconds = max(0.0, (current_real_time - self.world_start_time).total_seconds())

        # 1. Вычисление прошедших игровых лет
        years_passed = int(elapsed_seconds // REAL_SECONDS_PER_GAME_YEAR)
        rem_seconds = elapsed_seconds % REAL_SECONDS_PER_GAME_YEAR

        # 2. Вычисление прошедших игровых месяцев (каждый месяц = 1/12 года = 86400 сек)
        months_passed = int(rem_seconds // REAL_SECONDS_PER_GAME_MONTH)
        rem_seconds %= REAL_SECONDS_PER_GAME_MONTH

        # 3. Вычисление прошедших игровых дней (каждый день = 2880 сек)
        days_passed = int(rem_seconds // REAL_SECONDS_PER_GAME_DAY)
        rem_seconds %= REAL_SECONDS_PER_GAME_DAY

        # 4. Вычисление прошедших игровых часов (каждый час = 120 сек)
        hours_passed = int(rem_seconds // REAL_SECONDS_PER_GAME_HOUR)
        rem_seconds %= REAL_SECONDS_PER_GAME_HOUR

        # 5. Вычисление прошедших игровых минут (1 игровой час = 120 сек => 1 игровая мин = 2 сек)
        minutes_passed = int(rem_seconds // 2)

        # Собираем итоговую дату
        current_year = STARTING_GAME_YEAR + years_passed
        current_month = STARTING_GAME_MONTH + months_passed  # 1-12
        current_day = STARTING_GAME_DAY + days_passed        # 1-30
        current_hour = hours_passed                          # 0-23
        current_minute = minutes_passed                      # 0-59

        return GameDate(
            year=current_year,
            month=current_month,
            day=current_day,
            hour=current_hour,
            minute=current_minute
        )

    def calculate_age_in_game_years(self, birth_real_datetime: datetime, current_real_datetime: Optional[datetime] = None) -> int:
        """
        Вычисляет возраст персонажа в игровых годах на основе реальной даты создания/рождения.
        """
        birth_game_date = self.get_game_date(birth_real_datetime)
        current_game_date = self.get_game_date(current_real_datetime)
        
        age = current_game_date.year - birth_game_date.year
        if (current_game_date.month, current_game_date.day) < (birth_game_date.month, birth_game_date.day):
            age -= 1
        return max(0, age)


class GameTimeManager:
    """
    Менеджер времени игрового ядра. Отслеживает смену игровых суток, месяцев и лет 
    в режиме реального времени и рассылает события в EventBus.
    """

    def __init__(self, calendar: GameCalendar, event_bus: EventBus) -> None:
        self.calendar = calendar
        self.event_bus = event_bus

        # Кэш последнего зафиксированного состояния времени для отслеживания изменений
        self._last_known_date: Optional[GameDate] = None

        logger.info("GameTimeManager initialized successfully.")

    async def advance_time(self) -> None:
        """
        Вызывается на каждом тике игрового движка (GameEngine).
        Проверяет, изменился ли игровой месяц или год, и при необходимости публикует события.
        """
        current_date = self.calendar.get_game_date()

        if self._last_known_date is None:
            self._last_known_date = current_date
            return

        # Проверка смены месяца
        if current_date.month != self._last_known_date.month or current_date.year != self._last_known_date.year:
            logger.info(f"📅 Game Month Changed: {current_date.month_name} {current_date.year}")
            
            await self.event_bus.publish(GameEvent(
                event_type=EventType.MONTH_CHANGED,
                payload={
                    "previous_month": self._last_known_date.month,
                    "new_month": current_date.month,
                    "year": current_date.year,
                    "game_date": current_date.to_dict()
                }
            ))

        # Проверка смены года
        if current_date.year != self._last_known_date.year:
            logger.info(f"🎆 NEW GAME YEAR ARRIVED: {current_date.year}!")
            
            await self.event_bus.publish(GameEvent(
                event_type=EventType.YEAR_CHANGED,
                payload={
                    "previous_year": self._last_known_date.year,
                    "new_year": current_date.year,
                    "game_date": current_date.to_dict()
                }
            ))

        # Обновляем состояние последнего зафиксированного времени
        self._last_known_date = current_date

    def get_current_date(self) -> GameDate:
        """
        Возвращает текущую игровою дату.
        """
        return self.calendar.get_game_date()
        