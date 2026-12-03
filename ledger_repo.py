"""
domain/interfaces/ledger_repository.py — Интерфейс репозитория финансового реестра в ISER.
Определяет контракт для записи, аудита и извлечения транзакционных логов экономической системы.
"""

from abc import ABC, abstractmethod
from typing import Optional, Sequence
from datetime import datetime
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LedgerEntry:
    """Доменное представление записи в финансовом реестре."""
    id: int
    sender_id: Optional[int]
    receiver_id: Optional[int]
    amount: int
    currency: str
    transaction_type: str
    description: Optional[str]
    created_at: datetime


class ILedgerRepository(ABC):
    """
    Абстрактный интерфейс портов репозитория финансового реестра.
    Гарантирует атомарность и полную прослеживаемость экономических операций.
    """

    @abstractmethod
    async def record_transaction(
        self,
        sender_id: Optional[int],
        receiver_id: Optional[int],
        amount: int,
        transaction_type: str,
        currency: str = "USD",
        description: Optional[str] = None,
    ) -> LedgerEntry:
        """Создает и сохраняет новую запись транзакции в реестре."""
        pass

    @abstractmethod
    async def get_by_id(self, entry_id: int) -> Optional[LedgerEntry]:
        """Возвращает запись транзакции по её первичному идентификатору."""
        pass

    @abstractmethod
    async def get_history_by_character(
        self,
        character_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> Sequence[LedgerEntry]:
        """Возвращает историю входящих и исходящих транзакций персонажа."""
        pass

    @abstractmethod
    async def get_total_volume(
        self,
        transaction_type: Optional[str] = None,
        since: Optional[datetime] = None
    ) -> int:
        """Рассчитывает суммарный объём денежных средств, прошедших через указанный тип транзакций."""
        pass
        