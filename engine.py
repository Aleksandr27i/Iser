"""
core/engine.py — Главное игровое ядро (Game Engine Master Orchestrator) проекта ISER.
Управляет глобальным игровым циклом (Game Loop), фоновыми процессами мира, 
синхронизацией времени, обработкой событий и координацией всех игровых модулей.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Callable, Awaitable, Dict, List, Optional, Any

from core.game_time import GameTimeManager
from core.event_bus import EventBus, GameEvent, EventType
from core.exceptions import GameLogicError

logger = logging.getLogger("iser.core.engine")


class GameEngine:
    """
    Главный оркестратор игрового мира ISER.
    Отвечает за непрерывный игровой цикл, обработку тиков мира, обновление 
    состояний персонажей, экономические расчёты и диспетчеризацию фоновых задач.
    """

    def __init__(
        self,
        event_bus: EventBus,
        time_manager: GameTimeManager,
        tick_interval_seconds: float = 1.0
    ) -> None:
        """
        Инициализация игрового движка.
        
        :param event_bus: Шина событий для межмодульного взаимодействия.
        :param time_manager: Менеджер игрового календаря и времени.
        :param tick_interval_seconds: Интервал реального времени в секундах между тиками игрового мира.
        """
        self.event_bus = event_bus
        self.time_manager = time_manager
        self.tick_interval_seconds = tick_interval_seconds

        self._is_running: bool = False
        self._loop_task: Optional[asyncio.Task] = None
        self._subsystems: Dict[str, Callable[[], Awaitable[None]]] = {}
        
        # Метрики производительности движка
        self.total_ticks_processed: int = 0
        self.last_tick_timestamp: Optional[datetime] = None
        self.average_tick_duration_ms: float = 0.0

        logger.info(
            f"GameEngine initialized with tick interval: {self.tick_interval_seconds}s"
        )

    def register_subsystem(self, name: str, subsystem_handler: Callable[[], Awaitable[None]]) -> None:
        """
        Регистрирует подсистему или модуль (экономика, бизнес, старение, погода), 
        которая будет вызываться на каждом тике игрового мира.
        
        :param name: Уникальное имя подсистемы.
        :param subsystem_handler: Асинхронная функция-обработчик тика подсистемы.
        """
        if name in self._subsystems:
            logger.warning(f"Subsystem '{name}' is already registered and will be updated.")
        
        self._subsystems[name] = subsystem_handler
        logger.info(f"Subsystem successfully registered in GameEngine: '{name}'")

    def unregister_subsystem(self, name: str) -> None:
        """
        Удаляет подсистему из цикла обработки тиков.
        """
        if name in self._subsystems:
            del self._subsystems[name]
            logger.info(f"Subsystem unregistered from GameEngine: '{name}'")

    async def start(self) -> None:
        """
        Запускает непрерывный игровой цикл (Game Loop) в фоновой асинхронной задаче.
        """
        if self._is_running:
            logger.warning("GameEngine is already running.")
            return

        self._is_running = True
        logger.info("Starting GameEngine main loop...")

        # Публикуем событие старта движка
        await self.event_bus.publish(GameEvent(
            event_type=EventType.WORLD_TICK, # Можно заменить на SYSTEM_STARTUP при необходимости
            payload={"status": "started", "timestamp": datetime.now(timezone.utc).isoformat()}
        ))

        # Запускаем фоновую задачу цикла мира
        self._loop_task = asyncio.create_task(self._game_loop())
        logger.info("GameEngine loop task successfully created and running.")

    async def stop(self) -> None:
        """
        Корректно останавливает игровой цикл и освобождает ресурсы движка.
        """
        if not self._is_running:
            logger.warning("GameEngine is not running.")
            return

        logger.info("Stopping GameEngine...")
        self._is_running = False

        if self._loop_task:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                logger.info("GameEngine loop task cancelled successfully.")
            self._loop_task = None

        logger.info(f"GameEngine stopped. Total ticks processed: {self.total_ticks_processed}")

    async def _game_loop(self) -> None:
        """
        Основной асинхронный цикл мира (Game Loop). 
        Работает непрерывно пока _is_running == True, вызывая тики подсистем.
        """
        logger.info("Game Loop execution started.")
        
        while self._is_running:
            loop_start_time = asyncio.get_event_loop().time()
            
            try:
                await self._process_tick()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Critical error occurred during GameEngine tick processing: {e}", exc_info=True)
                # Даем системе передышку при критической ошибке в тике, чтобы не спамить лог
                await asyncio.sleep(1.0)

            # Вычисление времени выполнения тика для метрик производительности
            loop_end_time = asyncio.get_event_loop().time()
            elapsed_seconds = loop_end_time - loop_start_time
            tick_duration_ms = elapsed_seconds * 1000.0

            # Скользящее среднее времени тика
            self.average_tick_duration_ms = (
                self.average_tick_duration_ms * 0.9 + tick_duration_ms * 0.1
                if self.average_tick_duration_ms > 0
                else tick_duration_ms
            )

            # Ожидание до следующего тика с учетом затраченного времени
            sleep_duration = max(0.0, self.tick_interval_seconds - elapsed_seconds)
            if sleep_duration > 0:
                await asyncio.sleep(sleep_duration)

    async def _process_tick(self) -> None:
        """
        Выполняет один полный игровой тик:
        1. Обновляет состояние игрового времени и календаря.
        2. Последовательно вызывает все зарегистрированные подсистемы.
        3. Обновляет статистику и счетчики движка.
        """
        self.total_ticks_processed += 1
        self.last_tick_timestamp = datetime.now(timezone.utc)

        # Шаг 1: Обновление игрового времени через TimeManager
        if self.time_manager:
            await self.time_manager.advance_time()

        # Шаг 2: Параллельный или последовательный вызов всех зарегистрированных подсистем мира
        if self._subsystems:
            subsystem_tasks = []
            for name, handler in self._subsystems.items():
                subsystem_tasks.append(self._safe_execute_subsystem(name, handler))
            
            # Выполняем тики подсистем параллельно с изоляцией ошибок
            await asyncio.gather(*subsystem_tasks, return_exceptions=True)

        # Каждые 1000 тиков логируем статистику производительности движка
        if self.total_ticks_processed % 1000 == 0:
            logger.info(
                f"GameEngine Health Check: Ticks={self.total_ticks_processed}, "
                f"Avg Tick Duration={self.average_tick_duration_ms:.2f}ms, "
                f"Active Subsystems={len(self._subsystems)}"
            )

    async def _safe_execute_subsystem(self, name: str, handler: Callable[[], Awaitable[None]]) -> None:
        """
        Безопасно выполняет тиковый обработчик подсистемы, перехватывая и логируя любые исключения, 
        чтобы сбой в одном модуле не обрушил весь игровой движок мира.
        """
        try:
            await handler()
        except Exception as e:
            logger.error(f"Error in subsystem '{name}' during world tick: {e}", exc_info=True)

    def get_engine_status(self) -> Dict[str, Any]:
        """
        Возвращает текущий статус и телеметрию игрового движка.
        """
        return {
            "is_running": self._is_running,
            "total_ticks_processed": self.total_ticks_processed,
            "last_tick_timestamp": self.last_tick_timestamp.isoformat() if self.last_tick_timestamp else None,
            "average_tick_duration_ms": round(self.average_tick_duration_ms, 3),
            "registered_subsystems_count": len(self._subsystems),
            "subsystems_list": list(self._subsystems.keys()),
            "tick_interval_seconds": self.tick_interval_seconds
        }
        