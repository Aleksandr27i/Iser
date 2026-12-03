"""
core/event_bus.py — Асинхронная шина событий (Event Bus) проекта ISER.
Реализует паттерн Publisher-Subscriber (Pub/Sub) для межмодульного взаимодействия,
обеспечивая изоляцию ошибок подписчиков и асинхронную доставку игровых событий.
"""

import asyncio
import logging
from typing import Callable, Awaitable, Dict, List, Set, Optional, Any

from core.events import GameEvent, EventType

logger = logging.getLogger("iser.core.event_bus")

# Определение типа для асинхронного обработчика события
EventHandlerType = Callable[[GameEvent], Awaitable[None]]


class EventBus:
    """
    Асинхронная шина событий. Управляет подписками модулей на события 
    и координирует их параллельную или последовательную доставку.
    """

    def __init__(self) -> None:
        # Словарь подписчиков: ключ — тип события, значение — список асинхронных функций-обработчиков
        self._subscribers: Dict[EventType, List[EventHandlerType]] = {}
        
        # Глобальные подписчики, получающие абсолютно все события (например, для аудита или логов)
        self._global_subscribers: List[EventHandlerType] = []
        
        # Блокировка для потокобезопасного/асинхронно-безопасного изменения списка подписчиков
        self._lock = asyncio.Lock()

        logger.info("EventBus initialized successfully.")

    async def subscribe(self, event_type: EventType, handler: EventHandlerType) -> None:
        """
        Подписывает обработчик на определенный тип игрового события.
        
        :param event_type: Тип события из перечисления EventType.
        :param handler: Асинхронная функция вида async def handler(event: GameEvent) -> None.
        """
        async with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            
            if handler not in self._subscribers[event_type]:
                self._subscribers[event_type].append(handler)
                logger.debug(f"Handler '{handler.__name__}' successfully subscribed to event type: '{event_type.value}'")
            else:
                logger.warning(f"Handler '{handler.__name__}' is already subscribed to event type: '{event_type.value}'")

    async def subscribe_global(self, handler: EventHandlerType) -> None:
        """
        Подписывает глобальный обработчик на все типы игровых событий.
        """
        async with self._lock:
            if handler not in self._global_subscribers:
                self._global_subscribers.append(handler)
                logger.debug(f"Global handler '{handler.__name__}' successfully subscribed.")

    async def unsubscribe(self, event_type: EventType, handler: EventHandlerType) -> None:
        """
        Удаляет подписку обработчика с определенного типа события.
        """
        async with self._lock:
            if event_type in self._subscribers and handler in self._subscribers[event_type]:
                self._subscribers[event_type].remove(handler)
                logger.debug(f"Handler '{handler.__name__}' unsubscribed from event type: '{event_type.value}'")

    async def publish(self, event: GameEvent) -> None:
        """
        Публикует игровое событие в шине. 
        Доставляет событие всем подписчикам конкретного типа и глобальным подписчикам 
        параллельно, изолируя ошибки каждого обработчика.
        
        :param event: Экземпляр объекта GameEvent.
        """
        handlers_to_call: List[EventHandlerType] = []

        # Сбор локальных подписчиков под блокировкой
        async with self._lock:
            type_handlers = self._subscribers.get(event.event_type, [])
            handlers_to_call.extend(type_handlers)
            handlers_to_call.extend(self._global_subscribers)

        if not handlers_to_call:
            logger.debug(f"No subscribers found for event type: '{event.event_type.value}' (ID: {event.event_id})")
            return

        logger.debug(
            f"Publishing event '{event.event_type.value}' (ID: {event.event_id}) "
            f"to {len(handlers_to_call)} subscribers."
        )

        # Создаем задачи для параллельного вызова всех обработчиков
        dispatch_tasks = [
            self._safe_execute_handler(handler, event)
            for handler in handlers_to_call
        ]

        # Выполняем все обработчики параллельно, игнорируя падения отдельных тасок (return_exceptions=True)
        results = await asyncio.gather(*dispatch_tasks, return_exceptions=True)

        # Проверяем на наличие непредвиденных системных сбоев в gather
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    f"Unexpected exception propagating from handler execution wrapper: {result}",
                    exc_info=result
                )

    async def _safe_execute_handler(self, handler: EventHandlerType, event: GameEvent) -> None:
        """
        Безопасно выполняет конкретный обработчик события, перехватывая любые исключения, 
        чтобы сбой в одном модуле не затронул остальных получателей события.
        """
        handler_name = getattr(handler, "__name__", str(handler))
        try:
            await handler(event)
        except Exception as e:
            logger.error(
                f"Error in event handler '{handler_name}' while processing event "
                f"'{event.event_type.value}' (ID: {event.event_id}): {e}",
                exc_info=True
            )

    async def clear(self) -> None:
        """
        Очищает все подписки в шине событий (полезно при тестировании или перезагрузке).
        """
        async with self._lock:
            self._subscribers.clear()
            self._global_subscribers.clear()
            logger.info("EventBus subscribers cleared completely.")


# Глобальный синглтон шины событий для использования во всем приложении ISER
global_event_bus = EventBus()
