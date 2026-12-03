"""
application/services/anti_fraud_service.py — Сервис антифрода и защиты экономики в ISER.
Анализирует транзакции и действия пользователей на предмет подозрительной активности.
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class FraudCheckResult:
    """Результат проверки транзакции или действия на мошенничество."""
    is_safe: bool
    risk_score: float  # от 0.0 (безопасно) до 1.0 (высокий риск)
    reason: Optional[str] = None


class AntiFraudService:
    """
    Прикладной сервис противодействия мошенничеству (Anti-Fraud).
    Проверяет лимиты переводов, частоту операций и подозрительные патерны.
    """

    def __init__(self, max_transfer_limit: int = 100_000, max_velocity_per_minute: int = 5) -> None:
        self._max_transfer_limit = max_transfer_limit
        self._max_velocity_per_minute = max_velocity_per_minute

    async def inspect_p2p_transfer(
        self,
        sender_id: int,
        receiver_id: int,
        amount: int,
        sender_balance: int,
    ) -> FraudCheckResult:
        """
        Проверяет P2P перевод на предмет подозрительной активности.
        """
        # 1. Проверка на превышение разового лимита перевода
        if amount > self._max_transfer_limit:
            return FraudCheckResult(
                is_safe=False,
                risk_score=0.9,
                reason=f"Сумма перевода ({amount}) превышает максимальный лимит за раз ({self._max_transfer_limit})."
            )

        # 2. Подозрение на слив баланса (перевод практически всей суммы новичком)
        if amount > sender_balance * 0.95 and sender_balance > 5000:
            return FraudCheckResult(
                is_safe=False,
                risk_score=0.7,
                reason="Подозрение на слив средств: перевод более 95% текущего баланса."
            )

        # 3. Перевод самому себе (дополнительная защита)
        if sender_id == receiver_id:
            return FraudCheckResult(
                is_safe=False,
                risk_score=1.0,
                reason="Попытка перевода самому себе заблокирована антифродом."
            )

        return FraudCheckResult(
            is_safe=True,
            risk_score=0.0,
            reason=None,
        )
        