"""
domain/policies/permadeath_policy.py — Доменная политика механики пермадета в ISER.
Инкапсулирует правила окончательной гибели персонажа, проверку предмета/страховки
реанимации и расчет штрафов при полной потере персонажа.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass(frozen=True, slots=True)
class PermadeathPolicy:
    """
    Чистая доменная политика пермадета (Domain Policy).
    Проверяет неизбежность окончательной смерти и определяет правила утилизации имущества.
    """
    allow_insurance_revival: bool = True
    base_cash_loss_percentage: float = 1.0  # 100% списание наличных при пермадете
    bank_retention_percentage: float = 0.0  # Процент сохранения банковского счета наследодателю

    def should_permadeath(
        self,
        current_health: int,
        has_revival_item: bool = False,
        has_active_insurance: bool = False
    ) -> bool:
        """
        Проверяет, должен ли персонаж погибнуть окончательно.
        Если HP <= 0 и отсутствуют средства спасения (предмет реанимации или страховка),
        наступает пермадет.
        """
        if current_health > 0:
            return False

        # Если есть специальный предмет спасения (например, "Нейро-дефибриллятор")
        if has_revival_item:
            return False

        # Если включена страховка и у игрока есть активный страховой полис
        if self.allow_insurance_revival and has_active_insurance:
            return False

        return True

    def calculate_estate_liquidation(
        self,
        cash_balance: int,
        bank_balance: int
    ) -> Dict[str, int]:
        """
        Рассчитывает ликвидацию имущества погибшего персонажа:
        - Потерянные наличные (уходят в мир/лут)
        - Изъятые средства
        - Наследуемая сумма (если применимо)
        """
        lost_cash = int(cash_balance * self.base_cash_loss_percentage)
        retained_bank = int(bank_balance * self.bank_retention_percentage)
        lost_bank = bank_balance - retained_bank

        return {
            "lost_cash": lost_cash,
            "lost_bank": lost_bank,
            "retained_bank": retained_bank,
            "total_financial_loss": lost_cash + lost_bank,
        }

    def get_death_summary(
        self,
        character_name: str,
        cause_of_death: str,
        level: int
    ) -> Dict[str, Any]:
        """
        Формирует итоговый отчёт о гибели персонажа для генерации некролога.
        """
        return {
            "character_name": character_name,
            "final_level": level,
            "cause_of_death": cause_of_death,
            "is_permanent": True,
            "status": "DEAD",
        }
        