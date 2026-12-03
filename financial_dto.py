"""
application/dto/financial_dto.py — Data Transfer Objects (DTO) финансовой системы ISER.
Определяет контракты данных для денежных переводов, балансов, банковских операций и истории транзакций.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass(frozen=True, slots=True)
class BalanceDTO:
    """DTO текущего финансового состояния персонажа."""
    character_id: int
    cash: int
    bank: int
    total_wealth: int
    currency_symbol: str = "₲"


@dataclass(frozen=True, slots=True)
class MoneyTransferRequestDTO:
    """Входящий DTO для инициации денежного перевода (P2P или банковского)."""
    sender_character_id: int
    receiver_character_id: int
    amount: int
    transfer_type: str = "p2p"  # "p2p" (наличные), "bank_wire" (банковский перевод)
    description: Optional[str] = None


@dataclass(frozen=True, slots=True)
class MoneyTransferResultDTO:
    """Исходящий DTO с результатом выполненной финансовой транзакции."""
    transaction_id: str
    sender_id: int
    receiver_id: int
    amount: int
    fee: int
    net_amount: int
    sender_new_balance: int
    timestamp: datetime


@dataclass(frozen=True, slots=True)
class BankOperationDTO:
    """DTO для операций пополнения/снятия средств через банк (Deposit / Withdraw)."""
    character_id: int
    operation: str  # "deposit" или "withdraw"
    amount: int


@dataclass(frozen=True, slots=True)
class LedgerEntryDTO:
    """DTO одной записи из истории транзакций (выписка по счету для бота и Mini App)."""
    transaction_id: str
    entry_type: str  # "transfer_in", "transfer_out", "salary", "tax", "purchase", "deposit", "withdraw"
    amount: int
    balance_after: int
    counterparty_name: Optional[str]
    description: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class FinancialStatementDTO:
    """Агрегированная финансовая сводка персонажа (для дашборда в Mini App)."""
    balance: BalanceDTO
    total_income_24h: int
    total_expenses_24h: int
    recent_transactions: List[LedgerEntryDTO]
    