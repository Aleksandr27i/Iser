"""
scheduler/registry.py — Реестр фоновых задач и игровых тиков проекта ISER.
Определяет логику выполнения периодических игровых процессов (старение персонажей,
развитие болезней, банковские проценты и налоги) с безопасным управлением сессиями БД.
"""

import logging
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from scheduler.manager import task_manager
from infrastructure.database.connection import db_manager

logger = logging.getLogger("iser.scheduler.registry")


class SchedulerRegistry:
    """
    Реестр фоновых задач игрового мира ISER.
    Содержит обработчики тиков и метод централизованной регистрации всех задач.
    """

    @staticmethod
    async def _safe_execute_task(task_name: str, coro_func) -> None:
        """
        Вспомогательный метод для безопасного выполнения фоновой задачи
        с изоляцией сессии БД и защитой от падения планировщика при исключениях.
        """
        logger.info(f"Scheduler Task Started: '{task_name}' at {datetime.now(timezone.utc)}")
        try:
            async with db_manager.session_scope() as session:
                await coro_func(session)
            logger.info(f"Scheduler Task Finished Successfully: '{task_name}'")
        except Exception as e:
            logger.error(f"Critical error in scheduler task '{task_name}': {e}", exc_info=True)

    # =========================================================================
    # ИГРОВЫЕ ЗАДАЧИ И ТИКЕРЫ (Game Task Handlers)
    # =========================================================================

    @classmethod
    async def task_world_aging(cls, session: AsyncSession) -> None:
        """
        Главный игровой тик старения мира (1 реальная неделя = 1 игровой год).
        Увеличивает возраст всех живых персонажей на 1 год, проверяет пороги смерти
        и триггерит механизмы пермадета (permadeath).
        """
        logger.info("Executing World Aging Tick: processing character birthdays and aging...")
        # TODO: Интегрировать CharacterRepository для массового обновления возраста персонажей
        # Пример:
        # repo = CharacterRepository(session)
        # await repo.increment_age_for_all_alive()
        await cls._simulate_async_delay()

    @classmethod
    async def task_disease_progression(cls, session: AsyncSession) -> None:
        """
        Ежедневный тик развития болезней и ухудшения здоровья персонажей.
        Ухудшает состояние больных персонажей, накладывает дебаффы или вызывает смерть.
        """
        logger.info("Executing Disease Progression Tick: evaluating active character illnesses...")
        # TODO: Интегрировать логику жизненных путей и болезней
        await cls._simulate_async_delay()

    @classmethod
    async def task_economic_cycle(cls, session: AsyncSession) -> None:
        """
        Экономический тик (начисление банковских процентов, выплата зарплат,
        списание налогов на имущество и обновление рыночных индексов).
        """
        logger.info("Executing Economic Cycle: computing bank interest, salaries, and taxes...")
        # TODO: Интегрировать экономический слой и транзакционный леджер
        await cls._simulate_async_delay()

    @staticmethod
    async def _simulate_async_delay() -> None:
        """Заглушка имитации асинхронной работы с базой данных."""
        import asyncio
        await asyncio.sleep(0.05)

    # =========================================================================
    # РЕГИСТРАЦИЯ ВСЕХ ЗАДАЧ (Registry Registration)
    # =========================================================================

    @classmethod
    def register_all_tasks(cls) -> None:
        """
        Регистрирует все фоновые задачи игрового мира в менеджере планировщика.
        Должен вызываться при старте приложения (в lifespan FastAPI или в polling.py).
        """
        logger.info("Registering all ISER game world background tasks...")

        # 1. Цикл старения мира: раз в неделю (168 часов = 1 игровой год)
        task_manager.register_aging_tick(
            task_func=lambda: cls._safe_execute_task("World Aging Tick", cls.task_world_aging),
            interval_hours=168
        )

        # 2. Цикл болезней: раз в сутки (24 часа)
        task_manager.register_disease_tick(
            task_func=lambda: cls._safe_execute_task("Disease Progression Tick", cls.task_disease_progression),
            interval_hours=24
        )

        # 3. Экономический цикл: ежедневно в полночь по Cron ('0 0 * * *')
        task_manager.register_economic_tick(
            task_func=lambda: cls._safe_execute_task("Economic Cycle Tick", cls.task_economic_cycle),
            cron_expression="0 0 * * *"
        )

        logger.info("All ISER background tasks registered successfully.")
        