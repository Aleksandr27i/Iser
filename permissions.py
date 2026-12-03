"""
core/permissions.py — Система контроля доступа и проверки прав (RBAC) проекта ISER.
Управляет иерархией административных рангов (0–12), проверкой привилегий,
правами владельца системы и декораторами защиты команд.
"""

import logging
from enum import IntEnum
from typing import Callable, Any, Optional, Set, List, Awaitable

from core.context import ExecutionContext, ExecutionContextManager
from core.exceptions import InsufficientAdminRankError, AuthorizationError, BannedUserError

logger = logging.getLogger("iser.core.permissions")

# Telegram ID главного владельца проекта (из требований ТЗ)
OWNER_TELEGRAM_ID: int = 8243240091


class AdminRank(IntEnum):
    """
    Иерархия административных и игровых рангов проекта ISER (от 0 до 12).
    Использует IntEnum для удобного сравнения уровней (например: rank >= AdminRank.ADMIN).
    """
    PLAYER = 0                      # Обычный игрок
    JUNIOR_MODERATOR = 1            # Младший модератор
    MODERATOR = 2                   # Модератор
    SENIOR_MODERATOR = 3            # Старший модератор
    JUNIOR_ADMINISTRATOR = 4        # Младший администратор
    ADMINISTRATOR = 5               # Администратор
    SENIOR_ADMINISTRATOR = 6        # Старший администратор
    ADMINISTRATION_CURATOR = 7      # Куратор Администрации
    DEPUTY_CHIEF_ADMIN = 8          # Заместитель главного администратора
    CHIEF_ADMINISTRATOR = 9         # Главный администратор
    DEPUTY_SPECIAL_ADMIN = 10       # Заместитель специального администратора
    SPECIAL_ADMINISTRATOR = 11      # Специальный администратор
    OWNER = 12                      # Владелец проекта (ID: 8243240091)

    @classmethod
    def get_title(cls, rank: int) -> str:
        """Возвращает текстовое наименование ранга по его числовому значению."""
        titles = {
            0: "Игрок",
            1: "Младший модератор",
            2: "Модератор",
            3: "Старший модератор",
            4: "Младший администратор",
            5: "Администратор",
            6: "Старший администратор",
            7: "Куратор Администрации",
            8: "Заместитель главного администратора",
            9: "Главный администратор",
            10: "Заместитель специального администратора",
            11: "Специальный администратор",
            12: "Владелец проекта"
        }
        return titles.get(rank, f"Неизвестный ранг ({rank})")


class PermissionChecker:
    """
    Сервис проверки прав доступа пользователя.
    Интегрирован с текущим контекстом выполнения (ExecutionContext).
    """

    @staticmethod
    def is_owner(user_id: int) -> bool:
        """
        Проверяет, является ли пользователь главным владельцем проекта по его Telegram ID.
        """
        return user_id == OWNER_TELEGRAM_ID

    @staticmethod
    def resolve_effective_rank(user_id: int, database_rank: int) -> int:
        """
        Определяет эффективный ранг пользователя. 
        Гарантирует, что владелец (OWNER_TELEGRAM_ID) всегда имеет максимальный ранг 12, 
        даже если в базе данных произошел сбой.
        """
        if user_id == OWNER_TELEGRAM_ID:
            return AdminRank.OWNER
        return max(0, min(database_rank, AdminRank.SPECIAL_ADMINISTRATOR))

    @staticmethod
    def require_rank(required_rank: int, context: Optional[ExecutionContext] = None) -> None:
        """
        Проверяет, обладает ли текущий пользователь требуемым рангом.
        Возбуждает InsufficientAdminRankError, если ранг недостаточен.
        
        :param required_rank: Минимальный требуемый ранг (0-12).
        :param context: Контекст выполнения (если None, берется из ExecutionContextManager).
        """
        ctx = context or ExecutionContextManager.get_current()
        
        # Принудительная проверка владельца
        effective_rank = (
            AdminRank.OWNER 
            if ctx.user_id == OWNER_TELEGRAM_ID 
            else ctx.admin_rank
        )

        if effective_rank < required_rank:
            logger.warning(
                f"Access denied for user {ctx.user_id}: required rank {required_rank}, "
                f"but user has effective rank {effective_rank}."
            )
            raise InsufficientAdminRankError(
                required_rank=required_rank,
                actual_rank=effective_rank
            )

    @staticmethod
    def require_owner(context: Optional[ExecutionContext] = None) -> None:
        """
        Проверяет, является ли текущий пользователь владельцем проекта (ранг 12).
        """
        ctx = context or ExecutionContextManager.get_current()
        if not PermissionChecker.is_owner(ctx.user_id) and ctx.admin_rank < AdminRank.OWNER:
            logger.warning(f"Owner-only access denied for user {ctx.user_id}.")
            raise AuthorizationError(
                message=f"User {ctx.user_id} attempted to execute owner-only action.",
                user_message="👑 Эта команда доступна исключительно Владельцу проекта.",
                error_code="OWNER_ONLY_ACTION"
            )


def require_admin(rank: int = AdminRank.JUNIOR_MODERATOR) -> Callable[..., Any]:
    """
    Декоратор для защиты функций сервисного слоя или обработчиков требуемым админ-рангом.
    
    Пример использования:
        @require_admin(AdminRank.ADMINISTRATOR)
        async def ban_user_service(target_id: int):
            ...
    """
    def decorator(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            PermissionChecker.require_rank(required_rank=rank)
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_owner_only() -> Callable[..., Any]:
    """
    Декоратор для защиты функций, доступных исключительно владельцу проекта (ID: 8243240091).
    """
    def decorator(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            PermissionChecker.require_owner()
            return await func(*args, **kwargs)
        return wrapper
    return decorator
    