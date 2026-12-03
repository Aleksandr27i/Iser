"""
core/clock.py — Серверные часы (Server Clock) проекта ISER.
Предоставляет централизованный источник текущего времени (UTC), 
поддерживает симуляцию времени для тестов и расчет временных интервалов.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional


class ServerClock:
    """
    Класс серверных часов. Инкапсулирует получение текущего времени (UTC), 
    позволяя при необходимости подменять время (Time Freezing / Time Traveling) 
    в целях тестирования и симуляции игровых процессов.
    """

    # Опциональное смещение времени (используется для юнит-тестов и отладки)
    _mock_offset: timedelta = timedelta(0)
    _frozen_datetime: Optional[datetime] = None

    @classmethod
    def now_utc(cls) -> datetime:
        """
        Возвращает текущую временную метку в UTC.
        Если время заморожено или установлено смещение, возвращает скорректированное время.
        
        :return: datetime в зоне UTC.
        """
        if cls._frozen_datetime is not None:
            return cls._frozen_datetime

        actual_time = datetime.now(timezone.utc)
        if cls._mock_offset != timedelta(0):
            return actual_time + cls._mock_offset

        return actual_time

    @classmethod
    def timestamp_now(cls) -> float:
        """
        Возвращает текущую временную метку в виде числа с плавающей точкой (Unix Timestamp).
        """
        return cls.now_utc().timestamp()

    @classmethod
    def freeze(cls, frozen_time: datetime) -> None:
        """
        Замораживает время на определенной отметке (удобно для детерминированных тестов).
        
        :param frozen_time: Объект datetime (желательно в UTC).
        """
        if frozen_time.tzinfo is None:
            frozen_time = frozen_time.replace(tzinfo=timezone.utc)
        cls._frozen_datetime = frozen_time

    @classmethod
    def unfreeze(cls) -> None:
        """
        Снимает заморозку времени и возвращает реальное системное время.
        """
        cls._frozen_datetime = None
        cls._mock_offset = timedelta(0)

    @classmethod
    def travel_forward(cls, delta: timedelta) -> None:
        """
        Переносит серверное время вперед на заданный интервал (delta).
        
        :param delta: Объект timedelta (например, timedelta(days=1)).
        """
        if cls._frozen_datetime is not None:
            cls._frozen_datetime += delta
        else:
            cls._mock_offset += delta

    @classmethod
    def travel_backward(cls, delta: timedelta) -> None:
        """
        Переносит серверное время назад на заданный интервал (delta).
        """
        if cls._frozen_datetime is not None:
            cls._frozen_datetime -= delta
        else:
            cls._mock_offset -= delta

    @classmethod
    def get_uptime_seconds(cls, start_time: datetime) -> float:
        """
        Вычисляет время безотказной работы (uptime) в секундах относительно времени запуска.
        
        :param start_time: Время старта сервера.
        :return: Количество прошедших секунд (float).
        """
        current = cls.now_utc()
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=timezone.utc)
        
        delta = current - start_time
        return max(0.0, delta.total_seconds())
        