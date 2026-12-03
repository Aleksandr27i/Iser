"""
application/handlers/event_handlers.py — Шина и обработчики доменных событий (Event Bus) ISER.
Реализует патерн Publish-Subscribe для реакции на бизнес-события системы.
"""

import logging
from typing import Dict, List, Callable, Awaitable, Type, Any

from domain.events.character_events import CharacterCreatedEvent, CharacterDiedEvent
from domain.events.economy_events import TransactionCompletedEvent, InsufficientFundsAttemptedEvent

logger = logging.getLogger(__name__)


class EventBus:
    """
    Шина доменных событий (Event Bus).
    Позволяет подписывать обработчики на определенные события и публиковать их асинхронно.
    """

    def __init__(self) -> None:
        self._subscribers: Dict[Type[Any], List[Callable[[Any], Awaitable[None]]]] = {}

    def subscribe(self, event_type: Type[Any], handler: Callable[[Any], Awaitable[None]]) -> None:
        """Подписывает асинхронный обработчик на конкретный класс события."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    async def publish(self, event: Any) -> None:
        """
        Публикует событие, вызывая все зарегистрированные обработчики.
        """
        event_type = type(event)
        handlers = self._subscribers.get(event_type, [])

        if not handlers:
            logger.debug(f"На событие {event_type.__name__} не подписано ни одного обработчика.")
            return

        for handler in handlers:
            try:
                await handler(event)
            except Exception as e:
                logger.error(f"Ошибка при обработке события {event_type.__name__} хендлером {handler.__name__}: {e}")


# --- Примеры стандартных обработчиков событий приложения ---

async def handle_character_created(event: CharacterCreatedEvent) -> None:
    """Обработчик события создания персонажа."""
    logger.info(f"[EVENT] Персонаж создан: ID={event.character_id}, Имя='{event.name}', Путь={event.life_path}")
    # Здесь можно добавить логику отправки приветственного сообщения в Telegram-бот


async def handle_transaction_completed(event: TransactionCompletedEvent) -> None:
    """Обработчик события успешного перевода денег."""
    logger.info(
        f"[EVENT] Транзакция P2P: От {event.sender_id} к {event.receiver_id} "
        f"сумма {event.amount} ({event.description})"
    )
    # Здесь можно добавить отправку пуш-уведомлений участникам через бота


async def handle_character_died(event: CharacterDiedEvent) -> None:
    """Обработчик события гибели персонажа."""
    logger.warning(f"[EVENT] Персонаж погиб: ID={event.character_id}, Причина: {event.cause_of_death}")
    # Здесь реализуется логика пермадета (закрытие сессии, архивация персонажа)


def register_default_event_handlers(event_bus: EventBus) -> None:
    """Регистрирует стандартные обработчики в шине событий."""
    event_bus.subscribe(CharacterCreatedEvent, handle_character_created)
    event_bus.subscribe(TransactionCompletedEvent, handle_transaction_completed)
    event_bus.subscribe(CharacterDiedEvent, handle_character_died)
    