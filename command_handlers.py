"""
application/handlers/command_handlers.py — Диспетчер и шина команд (Command Bus) ISER.
Связывает поступающие DTO команд с их соответствующими хендлерами в слое приложения.
"""

from typing import Dict, Any, Callable, Type, Awaitable
from dataclasses import dataclass

from domain.interfaces.repositories.character_repository import ICharacterRepository
from domain.interfaces.repositories.ledger_repository import ILedgerRepository

from application.commands.character.create_character import CreateCharacterCommand, CreateCharacterHandler
from application.commands.economy.transfer_money import TransferMoneyCommand, TransferMoneyHandler
from application.commands.character.process_aging import ProcessAgingCommand, ProcessAgingHandler


class CommandBus:
    """
    Шина команд (Command Bus).
    Регистрирует и выполняет обработчики для соответствующих команд изменения состояния.
    """

    def __init__(
        self,
        character_repo: ICharacterRepository,
        ledger_repo: ILedgerRepository,
    ) -> None:
        self._handlers: Dict[Type[Any], Callable[[Any], Awaitable[Any]]] = {}

        # Инициализация и регистрация обработчиков команд
        create_char_handler = CreateCharacterHandler(character_repo)
        transfer_money_handler = TransferMoneyHandler(character_repo, ledger_repo)
        process_aging_handler = ProcessAgingHandler(character_repo)

        self.register(CreateCharacterCommand, create_char_handler.execute)
        self.register(TransferMoneyCommand, transfer_money_handler.execute)
        self.register(ProcessAgingCommand, process_aging_handler.execute)

    def register(self, command_type: Type[Any], handler: Callable[[Any], Awaitable[Any]]) -> None:
        """Регистрирует обработчик для конкретного типа команды."""
        self._handlers[command_type] = handler

    async def execute(self, command: Any) -> Any:
        """
        Выполняет переданную команду, находя для неё зарегистрированный хендлер.

        Raises:
            ValueError: Если для команды не найден обработчик.
        """
        command_type = type(command)
        handler = self._handlers.get(command_type)

        if handler is None:
            raise ValueError(f"Не найден обработчик (Handler) для команды типа {command_type.__name__}")

        # Выполнение хендлера
        return await handler(command)
        