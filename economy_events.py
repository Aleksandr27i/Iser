"""
domain/events/economy_events.py — Доменные события экономической системы ISER.
Фиксируют транзакции, изменения баланса, пополнения фракционных казн 
и финансовую деятельность персонажей.
"""

from dataclasses import dataclass
from typing import Optional
from domain.events.base import DomainEvent


@dataclass(frozen=True, slots=True)
class TransactionCompletedEvent(DomainEvent):
    """Событие, возникающее при успешном завершении финансового перевода."""
    sender_id: Optional[int]
    receiver_id: Optional[int]
    amount: int
    currency: str = "USD"
    transaction_type: str = "P2P"  # P2P, BANK_DEPOSIT, BANK_WITHDRAWAL, SHOP_BUY, FACTION_TAX
    description: Optional[str] = None


@dataclass(frozen=True, slots=True)
class FactionTreasuryUpdatedEvent(DomainEvent):
    """Событие, возникающее при изменении бюджета/казны фракции."""
    faction_id: int
    actor_id: int  # Игрок, совершивший операцию (пополнение/снятие)
    old_amount: int
    new_amount: int
    operation: str  # "DEPOSIT" или "WITHDRAWAL"


@dataclass(frozen=True, slots=True)
class InsufficientFundsAttemptedEvent(DomainEvent):
    """Событие, фиксирующее неудачную попытку транзакции из-за недостатка средств."""
    character_id: int
    attempted_amount: int
    current_balance: int
    reason: str = "Insufficient balance for transaction"
    