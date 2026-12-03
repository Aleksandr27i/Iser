"""
domain/policies/aging_policy.py — Доменная политика старения и естественного угасания персонажа.
Содержит логику расчета физиологического возраста, применения возрастных дебаффов
и проверки наступившего естественного конца жизненного цикла.
"""

from dataclasses import dataclass
from typing import Dict, Any, Tuple


@dataclass(frozen=True, slots=True)
class AgingPolicy:
    """
    Чистая доменная политика старения.
    Определяет влияние возраста персонажа на его характеристики и жизнеспособность.
    """
    default_max_age_years: int = 70
    aging_threshold_years: int = 50  # Возраст, с которого начинаются возрастные дебаффы

    def is_natural_death(self, current_age_years: int, max_life_expectancy: int | None = None) -> bool:
        """
        Проверяет, наступила ли естественная смерть персонажа от старости.
        """
        limit = max_life_expectancy if max_life_expectancy is not None else self.default_max_age_years
        return current_age_years >= limit

    def calculate_stat_modifiers(self, current_age_years: int) -> Dict[str, float]:
        """
        Рассчитывает процентные модификаторы характеристик в зависимости от возраста.
        До порога aging_threshold_years штрафы отсутствуют (1.0).
        """
        if current_age_years <= self.aging_threshold_years:
            return {
                "max_health_modifier": 1.0,
                "stamina_regeneration": 1.0,
                "movement_speed": 1.0,
            }

        # Каждая декада после 50 лет снижает выносливость и максимальное здоровье
        years_over = current_age_years - self.aging_threshold_years
        debuff_factor = round(years_over * 0.015, 3)  # -1.5% в год после 50 лет

        return {
            "max_health_modifier": max(0.3, round(1.0 - debuff_factor, 3)),
            "stamina_regeneration": max(0.4, round(1.0 - debuff_factor * 1.2, 3)),
            "movement_speed": max(0.5, round(1.0 - debuff_factor * 0.8, 3)),
        }

    def process_aging_step(
        self, 
        current_age_years: int, 
        days_passed: int = 1,
        max_life_expectancy: int | None = None
    ) -> Tuple[int, bool, Dict[str, float]]:
        """
        Проводит шаг прогрессии возраста (например, по игровым дням).
        Возвращает: (новый_возраст, флаг_смерти_от_старости, словарик_модификаторов).
        """
        # Считаем, что 365 дней = +1 год в игровом цикле
        new_age = current_age_years + (days_passed // 365)
        died_of_old_age = self.is_natural_death(new_age, max_life_expectancy)
        modifiers = self.calculate_stat_modifiers(new_age)

        return new_age, died_of_old_age, modifiers
        