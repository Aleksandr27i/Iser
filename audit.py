"""
logging/audit.py — Система аудита безопасности и транзакций проекта ISER.
Ведет структурированный и защищенный журнал критических игровых событий 
(финансовые переводы, админ-команды, пермадет, баны), обеспечивая античит-контроль.
"""

import logging
import json
import datetime
from typing import Any, Dict, Optional, Union
from enum import Enum

logger = logging.getLogger("iser.audit")


class AuditCategory(str, Enum):
    """Категории аудируемых событий в мире ISER."""
    FINANCE = "FINANCE"          # Денежные переводы, покупка недвижимости, казино
    ADMIN = "ADMIN"              # Административные команды, выдача предметов, варны
    SECURITY = "SECURITY"        # Вход, смена токенов, подозрительная активность
    CHARACTER = "CHARACTER"      # Создание, смена жизненного пути, пермадет (смерть)
    ECONOMY = "ECONOMY"          # Налоговые списания, банковские проценты, рынок


class AuditLogger:
    """
    Специализированный логгер для фиксации критических событий безопасности и экономики.
    Формирует строго структурированные записи с фиксацией инициатора, цели и метаданных.
    """

    @staticmethod
    def _log_event(
        category: AuditCategory,
        action: str,
        actor_id: Optional[Union[int, str]] = None,
        target_id: Optional[Union[int, str]] = None,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True
    ) -> None:
        """
        Внутренний метод формирования стандартизированной аудиторской записи.
        """
        audit_payload = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "category": category.value,
            "action": action.upper(),
            "actor_id": actor_id,
            "target_id": target_id,
            "success": success,
            "details": details or {}
        }

        # Выводим в выделенный логгер 'iser.audit' в виде JSON-строки 
        # для легкого парсинга внешними системами мониторинга (ELK, SIEM, Loki)
        log_message = json.dumps(audit_payload, ensure_ascii=False)
        
        if success:
            logger.info(f"[AUDIT] {log_message}")
        else:
            logger.warning(f"[AUDIT-FAILED] {log_message}")

    @classmethod
    def log_finance(
        cls,
        action: str,
        actor_id: Union[int, str],
        target_id: Optional[Union[int, str]],
        amount: float,
        currency: str = "ISER_COIN",
        details: Optional[Dict[str, Any]] = None,
        success: bool = True
    ) -> None:
        """Регистрация финансовых транзакций (переводы, депозиты, покупки)."""
        payload = {"amount": amount, "currency": currency, **(details or {})}
        cls._log_event(
            category=AuditCategory.FINANCE,
            action=action,
            actor_id=actor_id,
            target_id=target_id,
            details=payload,
            success=success
        )

    @classmethod
    def log_admin_action(
        cls,
        action: str,
        admin_id: Union[int, str],
        target_id: Optional[Union[int, str]],
        details: Optional[Dict[str, Any]] = None,
        success: bool = True
    ) -> None:
        """Регистрация административных действий и команд модерации."""
        cls._log_event(
            category=AuditCategory.ADMIN,
            action=action,
            actor_id=admin_id,
            target_id=target_id,
            details=details,
            success=success
        )

    @classmethod
    def log_character_event(
        cls,
        action: str,
        character_id: Union[int, str],
        user_id: Union[int, str],
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Регистрация жизненных вех персонажа (рождение, смена пути, пермадет)."""
        cls._log_event(
            category=AuditCategory.CHARACTER,
            action=action,
            actor_id=user_id,
            target_id=character_id,
            details=details,
            success=True
        )

    @classmethod
    def log_security(
        cls,
        action: str,
        user_id: Union[int, str],
        details: Optional[Dict[str, Any]] = None,
        success: bool = True
    ) -> None:
        """Регистрация событий безопасности (авторизация, антиспам, блокировки)."""
        cls._log_event(
            category=AuditCategory.SECURITY,
            action=action,
            actor_id=user_id,
            target_id=None,
            details=details,
            success=success
        )
        