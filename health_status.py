"""
domain/enums/health_status.py — Перечисление состояний здоровья персонажа в ISER.
Определяет физический статус игрока, пороги состояния 
и текстовые индикаторы для интерфейса.
"""

from enum import Enum


class HealthStatus(str, Enum):
    """
    Статусы физического состояния персонажа.
    """
    HEALTHY = "healthy"          # Здоров (HP > 75%)
    INJURED = "injured"          # Ранен (25% < HP <= 75%)
    CRITICAL = "critical"        # Критическое состояние (0% < HP <= 25%)
    DEAD = "dead"                # Мёртв (Permadeath, HP == 0)

    @property
    def display_name(self) -> str:
        """Возвращает текстовое представление статуса с эмодзи."""
        names = {
            HealthStatus.HEALTHY: "🟢 Здоров",
            HealthStatus.INJURED: "🟡 Ранен",
            HealthStatus.CRITICAL: "🔴 В критическом состоянии",
            HealthStatus.DEAD: "🪦 Мёртв",
        }
        return names.get(self, self.value)

    @classmethod
    def from_health(cls, current_hp: int, max_hp: int) -> "HealthStatus":
        """
        Определяет статус здоровья на основе текущего и максимального количества HP.
        """
        if current_hp <= 0:
            return cls.DEAD

        if max_hp <= 0:
            return cls.DEAD

        ratio = current_hp / max_hp

        if ratio > 0.75:
            return cls.HEALTHY
        elif ratio > 0.25:
            return cls.INJURED
        else:
            return cls.CRITICAL

    @property
    def can_act(self) -> bool:
        """Проверяет, может ли персонаж совершать активные действия (бой, перемещение, торговля)."""
        return self in (HealthStatus.HEALTHY, HealthStatus.INJURED, HealthStatus.CRITICAL)
        