"""
domain/value_objects/coordinates.py — Объект-значение координат в ISER.
Обеспечивает неизменяемость (immutability), вычисление расстояний 
и валидацию географических или секторных координат на игровой карте.
"""

from dataclasses import dataclass
import math
from typing import Self


@dataclass(frozen=True, slots=True)
class Coordinates:
    """
    Неизменяемый (Immutable) объект-значение координат (X, Y, Зона).
    Представляет позицию персонажа или объекта в игровом мире.
    """
    x: int
    y: int
    zone_id: int = 1  # Идентификатор игрового сектора / района / карты

    def distance_to(self, other: Self) -> float:
        """
        Вычисляет евклидово расстояние до другой точки. 
        Если точки находятся в разных зонах, возвращает бесконечность.
        """
        if self.zone_id != other.zone_id:
            return float("inf")
        
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)

    def manhattan_distance_to(self, other: Self) -> int:
        """
        Вычисляет манхэттенское расстояние (по сетке кварталов/улиц).
        """
        if self.zone_id != other.zone_id:
            return -1
        
        return abs(self.x - other.x) + abs(self.y - other.y)

    def shift(self, dx: int, dy: int) -> Self:
        """
        Возвращает новый экземпляр координат со смещением (сохраняя immutability).
        """
        return Coordinates(x=self.x + dx, y=self.y + dy, zone_id=self.zone_id)

    def __str__(self) -> str:
        return f"[{self.zone_id}] ({self.x}, {self.y})"
        