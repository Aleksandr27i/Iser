"""
domain/enums/life_paths.py — Перечисление жизненных путей персонажей в ISER.
Определяет варианты предыстории, влияющие на стартовые атрибуты и ролевой статус.
"""

from enum import Enum
from typing import Dict, Any


class LifePath(str, Enum):
    """
    Варианты предыстории персонажа (Life Paths).
    """
    STREET_KID = "street_kid"    # Уличный делец / Дитя улиц
    CORPORATE = "corporate"      # Корпорат / Выходец из конгломерата
    NOMAD = "nomad"              # Кочевник / Бродяга пустошей
    SOLO = "solo"                # Наёмник / Частный оперативник

    @property
    def display_name(self) -> str:
        """Возвращает отображаемое имя жизненного пути."""
        names = {
            LifePath.STREET_KID: "🌆 Дитя Улиц",
            LifePath.CORPORATE: "💼 Корпорат",
            LifePath.NOMAD: "🌵 Кочевник",
            LifePath.SOLO: "⚔️ Наёмник",
        }
        return names.get(self, self.value)

    @property
    def description(self) -> str:
        """Возвращает текстовое описание предыстории."""
        descriptions = {
            LifePath.STREET_KID: (
                "Вы выросли в теневых кварталах города. Отлично разбираетесь в уличных "
                "законах, имеете связи среди банд и стартуете с повышенным навыком уклонения."
            ),
            LifePath.CORPORATE: (
                "Бывший сотрудник высокой корпоративной иерархии. Стартуете с увеличенным "
                "начальным капиталом на банковском счёте и доступом к закрытым финансовым рынкам."
            ),
            LifePath.NOMAD: (
                "Свободный скиталец из внешней зоны. Обладаете высокой выносливостью, "
                "навыками выживания и повышенным стартовым запасом здоровья."
            ),
            LifePath.SOLO: (
                "Профессиональный боец-одиночка. Стартуете с базовым боевым снаряжением "
                "и увеличенным начальным уроном в стычках."
            ),
        }
        return descriptions.get(self, "")

    def get_starting_bonuses(self) -> Dict[str, Any]:
        """
        Возвращает стартовые атрибуты и ресурсы для выбранного жизненного пути.
        """
        bonuses = {
            LifePath.STREET_KID: {
                "starting_cash": 1500,
                "starting_bank": 200,
                "health_bonus": 0,
                "agility_bonus": 2,
            },
            LifePath.CORPORATE: {
                "starting_cash": 500,
                "starting_bank": 5000,
                "health_bonus": -10,
                "charisma_bonus": 3,
            },
            LifePath.NOMAD: {
                "starting_cash": 800,
                "starting_bank": 0,
                "health_bonus": 25,
                "survival_bonus": 2,
            },
            LifePath.SOLO: {
                "starting_cash": 1000,
                "starting_bank": 500,
                "health_bonus": 10,
                "combat_bonus": 2,
            },
        }
        return bonuses.get(self, {"starting_cash": 1000, "starting_bank": 0})
        