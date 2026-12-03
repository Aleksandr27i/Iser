"""
infrastructure/database/health.py — Модуль проверки здоровья и метрик БД проекта ISER.
Предоставляет инструменты для мониторинга доступности PostgreSQL, 
измерения латентности запросов и анализа состояния пула соединений SQLAlchemy.
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import QueuePool

from infrastructure.database.connection import db_manager

logger = logging.getLogger("iser.infrastructure.database.health")


@dataclass
class DatabaseHealthReport:
    """
    Структура данных с результатами проверки здоровья базы данных.
    """
    is_healthy: bool
    latency_ms: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    pool_size: Optional[int] = None
    checked_out_connections: Optional[int] = None
    overflow_connections: Optional[int] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Сериализует отчет в словарь для административных панелей и логов."""
        return {
            "is_healthy": self.is_healthy,
            "latency_ms": round(self.latency_ms, 2),
            "timestamp": self.timestamp.isoformat(),
            "pool_size": self.pool_size,
            "checked_out_connections": self.checked_out_connections,
            "overflow_connections": self.overflow_connections,
            "error_message": self.error_message,
        }


class DatabaseHealthChecker:
    """
    Сервис диагностики состояния базы данных PostgreSQL.
    """

    @staticmethod
    async def check_health() -> DatabaseHealthReport:
        """
        Выполняет комплексную проверку здоровья базы данных:
        1. Измеряет время отклика (latency) на тестовый запрос 'SELECT 1'.
        2. Считывает текущие метрики пула соединений SQLAlchemy (если используется QueuePool).
        
        :return: Объект DatabaseHealthReport с результатами проверки.
        """
        start_time = time.perf_counter()
        is_healthy = False
        error_msg: Optional[str] = None

        pool_size: Optional[int] = None
        checked_out: Optional[int] = None
        overflow: Optional[int] = None

        try:
            # Проверяем инициализацию движка
            engine = db_manager.engine

            # Выполняем легкий тестовый запрос для проверки связи
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            
            is_healthy = True

            # Извлекаем метрики пула соединений, если применимо
            pool = engine.pool
            if isinstance(pool, QueuePool):
                pool_size = pool.size()
                checked_out = pool.checkedout()
                overflow = pool.overflow()

        except SQLAlchemyError as sa_err:
            error_msg = f"SQLAlchemy error: {str(sa_err)}"
            logger.error(f"Database health check failed (SQLAlchemy error): {sa_err}", exc_info=True)
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(f"Database health check failed with unexpected error: {e}", exc_info=True)

        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000.0

        if not is_healthy:
            logger.warning(f"Database is unhealthy! Latency: {latency_ms:.2f}ms. Error: {error_msg}")
        else:
            logger.debug(f"Database health check passed successfully. Latency: {latency_ms:.2f}ms")

        return DatabaseHealthReport(
            is_healthy=is_healthy,
            latency_ms=latency_ms,
            pool_size=pool_size,
            checked_out_connections=checked_out,
            overflow_connections=overflow,
            error_message=error_msg
        )
        