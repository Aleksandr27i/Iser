"""
logging/formatters.py — Специализированные форматтеры логов для проекта ISER.
Предоставляет структурированный JSON-форматтер для продакшн систем мониторинга 
и цветной консольный форматтер для локальной разработки.
"""

import logging
import json
import datetime
from typing import Any, Dict, Optional


class JsonLogFormatter(logging.Formatter):
    """
    Форматтер для вывода логов в формате JSON.
    Используется в продакшн-окружении для интеграции с системами сбора логов 
    (ELK Stack, Grafana Loki, Datadog, Prometheus).
    """

    def format(self, record: logging.LogRecord) -> str:
        # Базовая структура лог-записи
        log_data: Dict[str, Any] = {
            "timestamp": datetime.datetime.fromtimestamp(record.created, datetime.timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Внедряем дополнительные атрибуты (extra), если они переданы (например, user_id, character_id)
        if hasattr(record, "user_id") and record.user_id is not None:
            log_data["user_id"] = record.user_id
        if hasattr(record, "character_id") and record.character_id is not None:
            log_data["character_id"] = record.character_id

        # Если в записи присутствует информация об исключении (exc_info), сериализуем стектрейс
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if record.exc_text:
            log_data["exc_text"] = record.exc_text

        return json.dumps(log_data, ensure_ascii=False)


class ColoredConsoleFormatter(logging.Formatter):
    """
    Цветной консольный форматтер для локальной разработки и отладки.
    Добавляет ANSI-окраску уровней логирования и структурированные префиксы.
    """

    # ANSI-коды цветов для терминала
    RESET = "\033[0m"
    COLORS = {
        logging.DEBUG: "\033[36m",    # Cyan
        logging.INFO: "\033[32m",     # Green
        logging.WARNING: "\033[33m",  # Yellow
        logging.ERROR: "\033[31m",    # Red
        logging.CRITICAL: "\033[35m", # Magenta
    }

    def __init__(self, datefmt: Optional[str] = "%Y-%m-%d %H:%M:%S") -> None:
        super().__init__(datefmt=datefmt)

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelno, self.RESET)
        timestamp = self.formatTime(record, self.datefmt)
        
        # Формируем цветной уровень и имя логгера
        level_label = f"{color}[{record.levelname}]({record.name}){self.RESET}"
        
        # Проверяем наличие контекстных полей (user_id / character_id)
        context_str = ""
        if hasattr(record, "user_id") or hasattr(record, "character_id"):
            ctx_parts = []
            if getattr(record, "user_id", None):
                ctx_parts.append(f"U:{record.user_id}")
            if getattr(record, "character_id", None):
                ctx_parts.append(f"C:{record.character_id}")
            if ctx_parts:
                context_str = f"[{' | '.join(ctx_parts)}] "

        message = record.getMessage()
        formatted_message = f"{timestamp} {level_label}: {context_str}{message}"

        # Добавляем стектрейс ошибки при наличии
        if record.exc_info:
            exc_text = self.formatException(record.exc_info)
            formatted_message += f"\n{color}{exc_text}{self.RESET}"

        return formatted_message
        