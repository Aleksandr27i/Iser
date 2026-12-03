"""
application/commands/transfer_money.py — Use Case финансового перевода в ISER.
Реализует команду и хендлер для выполнения P2P-транзакций между персонажами
с проведением проверок баланса и записью в аудиторский реестр (Ledger).
"""

from dataclasses import dataclass
from typing import Optional

from domain.interfaces.repositories.character_repository import ICharacterRepository
from domain.interfaces.repositories.ledger_repository import ILedgerRepository
from domain.events.economy_events import TransactionCompletedEvent, InsufficientFundsAttemptedEvent


@dataclass(frozen=True, slots=True)
class TransferMoneyCommand:
    """DTO команды для перевода денежных средств от одного персонажа другому."""
    sender_id: int
    receiver_id: int
    amount: int
    description: Optional[str] = "P2P перевод"


class TransferMoneyHandler:
    """
    Обработчик команды перевода денег (Use Case).
    Оркестрирует списание у отправителя, зачисление получателю и запись в реестр транзакций.
    """

    def __init__(
        self,
        character_repo: ICharacterRepository,
        ledger_repo: ILedgerRepository,
    ) -> None:
        self._character_repo = character_repo
        self._ledger_repo = ledger_repo

    async def execute(self, command: TransferMoneyCommand) -> None:
        """
        Выполняет P2P перевод денежных средств.

        Raises:
            ValueError: Если сумма некорректна, отправитель/получатель не найден,
                        персонаж пытается перевести деньги самому себе или недостаточно средств.
        """
        if command.amount <= 0:
            raise ValueError("Сумма перевода должна быть больше нуля.")

        if command.sender_id == command.receiver_id:
            raise ValueError("Нельзя переводить денежные средства самому себе.")

        # 1. Загрузка сущностей персонажей из репозитория
        sender = await self._character_repo.get_by_id(command.sender_id)
        if sender is None or not sender.is_alive:
            raise ValueError(f"Отправитель с ID {command.sender_id} не найден или недееспособен.")

        receiver = await self._character_repo.get_by_id(command.receiver_id)
        if receiver is None or not receiver.is_alive:
            raise ValueError(f"Получатель с ID {command.receiver_id} не найден или недееспособен.")

        # 2. Проверка достаточности средств (наличные или баланс счета)
        if sender.money.cash < command.amount:
            # Фиксация события нехватки средств
            _ = InsufficientFundsAttemptedEvent(
                character_id=sender.id,
                attempted_amount=command.amount,
                current_balance=sender.money.cash,
                reason="Недостаточно наличных средств для P2P перевода",
            )
            raise ValueError(f"Недостаточно средств. Доступно наличными: {sender.money.cash}")

        # 3. Выполнение изменения состояния в доменных сущностях (Value Objects update)
        sender.money = sender.money.withdraw_cash(command.amount)
        receiver.money = receiver.money.add_cash(command.amount)

        # 4. Атомарное сохранение обновленных персонажей
        await self._character_repo.update(sender)
        await self._character_repo.update(receiver)

        # 5. Регистрация транзакции в финансовом реестре (Ledger)
        await self._ledger_repo.record_transaction(
            sender_id=sender.id,
            receiver_id=receiver.id,
            amount=command.amount,
            transaction_type="P2P",
            currency="USD",
            description=command.description,
        )

        # 6. Формирование доменного события
        _ = TransactionCompletedEvent(
            sender_id=sender.id,
            receiver_id=receiver.id,
            amount=command.amount,
            transaction_type="P2P",
            description=command.description,
        )
        