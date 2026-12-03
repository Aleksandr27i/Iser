"""
scheduler/manager.py — Высокоуровневый менеджер фоновых задач и игровых циклов ISER.
Управляет жизненными циклами мира (ускоренное время: 1 неделя = 1 год), 
начислением зарплат, прогрессированием болезней, экономическими тиками и логированием.
"""

import logging
from typing import Callable, Awaitable, Any, Optional
from datetime import datetime, timezone

from scheduler import game_scheduler, SchedulerError

logger = logging.getLogger("iser.scheduler.manager")


class TaskManager:
    """
    Класс-управленец для подсистемы фоновых задач (Scheduler Task Manager).
    Предоставляет методы быстрого вешания и контроля игровых тиков мира ISER.
    """

    def __init__(self) -> None:
        self._scheduler = game_scheduler

    def start_scheduler(self) -> None:
        """Запускает фоновые службы планировщика."""
        if not self._scheduler.is_running:
            self._scheduler.start()
            logger.info("TaskManager: Game scheduler service initialized and running.")

    def stop_scheduler(self) -> None:
        """Корректно останавливает фоновые службы планировщика."""
        if self._scheduler.is_running:
            self._scheduler.shutdown(wait=True)
            logger.info("TaskManager: Game scheduler service stopped.")

    # =========================================================================
    # ИГРОВЫЕ ТИКИ И РАСПИСАНИЯ (Game World Ticks & Schedules)
    # =========================================================================

    def register_aging_tick(
        self,
        task_func: Callable[[], Awaitable[None]],
        interval_hours: int = 168
    ) -> None:
        """
        Регистрирует главный игровой цикл старения и смены года (Age Progression).
        По умолчанию 168 часов (1 неделя реального времени) = 1 игровой год.
        
        :param task_func: Асинхронная функция обработки старения всех живых персонажей.
        :param interval_hours: Интервал смены года в часах (default: 168h = 7 days).
        """
        job_id = "game_world_aging_tick"
        logger.info(f"Registering Game World Aging Tick (interval: {interval_hours} hours)...")
        self._scheduler.add_interval_job(
            func=task_func,
            job_id=job_id,
            hours=interval_hours
        )

    def register_disease_tick(
        self,
        task_func: Callable[[], Awaitable[None]],
        interval_hours: int = 24
    ) -> None:
        """
        Регистрирует ежедневный цикл развития болезней и ухудшения здоровья персонажей.
        
        :param task_func: Асинхронная функция обработки прогрессии заболеваний.
        :param interval_hours: Интервал проверки в часах (default: 24h).
        """
        job_id = "character_disease_progression_tick"
        logger.info(f"Registering Disease Progression Tick (interval: {interval_hours} hours)...")
        self._scheduler.add_interval_job(
            func=task_func,
            job_id=job_id,
            hours=interval_hours
        )

    def register_economic_tick(
        self,
        task_func: Callable[[], Awaitable[None]],
        cron_expression: str = "0 0 * * *"
    ) -> None:
        """
        Регистрирует экономический цикл (начисление банковских процентов, 
        списание налогов на недвижимость, обновление цен на рынке).
        
        :param task_func: Асинхронная функция выполнения банковского реестра (Ledger).
        :param cron_expression: Cron-выражение (default: раз в сутки в полночь).
        """
        job_id = "economy_daily_payout_and_taxes"
        logger.info(f"Registering Economic Payout & Tax Tick (cron: '{cron_expression}')...")
        self._scheduler.add_cron_job(
            func=task_func,
            job_id=job_id,
            cron_expression=cron_expression
        )

    def register_custom_job(
        self,
        job_id: str,
        task_func: Callable[..., Awaitable[Any]],
        seconds: int = 0,
        minutes: int = 0,
        hours: int = 0
    ) -> None:
        """
        Универсальный метод добавления пользовательской фоновой задачи.
        """
        logger.info(f"Registering custom job '{job_id}'...")
        self._scheduler.add_interval_job(
            func=task_func,
            job_id=job_id,
            seconds=seconds,
            minutes=minutes,
            hours=hours
        )

    def cancel_job(self, job_id: str) -> bool:
        """
        Удаляет задачу из планировщика по её идентификатору.
        """
        logger.info(f"Attempting to cancel job '{job_id}'...")
        return self._scheduler.remove_job(job_id)


# Глобальный синглтон менеджера задач ISER
task_manager = TaskManager()
