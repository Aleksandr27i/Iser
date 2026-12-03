"""
core/feature_flags.py — Система флажков функций (Feature Flags) проекта ISER.
Позволяет динамически управлять доступностью игровых модулей, подсистем и фич 
в реальном времени (включать, выключать, отправлять на техническое обслуживание).
"""

import logging
from typing import Dict, Any, Callable, Optional, Awaitable, Set
from dataclasses import dataclass, field

from core.exceptions import IserBaseException, GameLogicError
from core.context import ExecutionContext, ExecutionContextManager

logger = logging.getLogger("iser.core.feature_flags")


class FeatureDisabledError(GameLogicError):
    """Возникает при попытке использовать отключенную администратором или систему функцию."""
    default_message = "Запрашиваемый игровой функционал временно отключен."
    default_user_message = "🚧 Данная функция временно отключена или находится на техническом обслуживании."
    default_error_code = "FEATURE_DISABLED"

    def __init__(self, feature_key: str, reason: Optional[str] = None, **kwargs: Any) -> None:
        user_msg = f"🚧 Функция **{feature_key}** временно недоступна."
        if reason:
            user_msg += f"\nПричина: {reason}"
        super().__init__(
            message=f"Feature '{feature_key}' is disabled. Reason: {reason or 'Not specified'}",
            user_message=user_msg,
            payload={"feature_key": feature_key, "reason": reason},
            **kwargs
        )


@dataclass
class FeatureToggle:
    """
    Информация о состоянии конкретного флажка функции.
    """
    key: str
    is_enabled: bool = True
    description: str = ""
    maintenance_reason: Optional[str] = None
    allowed_admin_rank_bypass: int = 10  # Ранг администратора, игнорирующий отключение фичи


class FeatureFlagsManager:
    """
    Центральный менеджер управления Feature Flags для проекта ISER.
    Поддерживает хранение в памяти с возможностью синхронизации с базой данных или Redis.
    """

    def __init__(self) -> None:
        self._flags: Dict[str, FeatureToggle] = {}
        
        # Инициализация базовых системных флажков по умолчанию
        self._init_default_flags()
        logger.info(f"FeatureFlagsManager initialized with {len(self._flags)} default flags.")

    def _init_default_flags(self) -> None:
        """Регистрирует базовые флажки функций игрового мира при старте."""
        defaults = [
            FeatureToggle(key="economy", is_enabled=True, description="Экономическая система, переводы и балансы"),
            FeatureToggle(key="banking", is_enabled=True, description="Банковские вклады, кредиты и счета"),
            FeatureToggle(key="business", is_enabled=True, description="Владение и управление бизнесами"),
            FeatureToggle(key="casino", is_enabled=True, description="Азартные игры, слоты, казино и кости"),
            FeatureToggle(key="admin_commands", is_enabled=True, description="Административный панельный функционал"),
            FeatureToggle(key="character_creation", is_enabled=True, description="Создание новых персонажей"),
            FeatureToggle(key="market", is_enabled=True, description="Игровой рынок и торговля между игроками"),
        ]
        for flag in defaults:
            self._flags[flag.key] = flag

    def set_flag(
        self,
        key: str,
        is_enabled: bool,
        description: Optional[str] = None,
        maintenance_reason: Optional[str] = None,
        bypass_rank: int = 10
    ) -> None:
        """
        Устанавливает или изменяет состояние флажка функции.
        """
        existing = self._flags.get(key)
        desc = description or (existing.description if existing else "")
        
        self._flags[key] = FeatureToggle(
            key=key,
            is_enabled=is_enabled,
            description=desc,
            maintenance_reason=maintenance_reason,
            allowed_admin_rank_bypass=bypass_rank
        )
        logger.info(
            f"Feature flag '{key}' updated: enabled={is_enabled}, "
            f"reason={maintenance_reason or 'None'}"
        )

    def is_enabled(self, key: str, user_rank: int = 0) -> bool:
        """
        Проверяет, включена ли функция. 
        Администраторы с высоким рангом (по умолчанию от 10) могут обходить отключение 
        для тестирования и отладки.
        
        : ключ функции.
        :param user_rank: Ранг проверяемого пользователя.
        :return: True, если функция доступна.
        """
        toggle = self._flags.get(key)
        if not toggle:
            # Если флажок не зарегистрирован, по умолчанию считаем фичу включенной
            return True

        if toggle.is_enabled:
            return True

        # Если фича выключена, проверяем, есть ли у пользователя право обхода (bypass)
        if user_rank >= toggle.allowed_admin_rank_bypass:
            return True

        return False

    def require_active(self, key: str, context: Optional[ExecutionContext] = None) -> None:
        """
        Проверяет доступность функции. Возбуждает FeatureDisabledError, если она отключена.
        
        :param key: Ключ функции.
        :param context: Контекст выполнения (для проверки ранга администратора).
        :raises FeatureDisabledError: Если функция недоступна.
        """
        ctx = context or ExecutionContextManager.get_current()
        user_rank = ctx.admin_rank

        toggle = self._flags.get(key)
        if toggle and not toggle.is_enabled:
            # Проверка бэпаса по рангу
            if user_rank >= toggle.allowed_admin_rank_bypass:
                logger.debug(f"User {ctx.user_id} bypassed disabled feature '{key}' due to admin rank {user_rank}.")
                return

            logger.warning(f"Access to disabled feature '{key}' blocked for user {ctx.user_id}.")
            raise FeatureDisabledError(feature_key=key, reason=toggle.maintenance_reason)

    def get_all_flags(self) -> Dict[str, Dict[str, Any]]:
        """
        Возвращает состояние всех зарегистрированных флажков (для админ-панели).
        """
        return {
            key: {
                "is_enabled": t.is_enabled,
                "description": t.description,
                "maintenance_reason": t.maintenance_reason,
                "bypass_rank": t.allowed_admin_rank_bypass
            }
            for key, t in self._flags.items()
        }


# Глобальный синглтон менеджера флажков функций
feature_flags = FeatureFlagsManager()


def require_feature(feature_key: str) -> Callable[..., Any]:
    """
    Декоратор для защиты хендлеров и сервисных функций проверкой Feature Flag.
    
    Пример использования:
        @require_feature("casino")
        async def play_slots_service(bet: float):
            ...
    """
    def decorator(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            feature_flags.require_active(feature_key)
            return await func(*args, **kwargs)
        return wrapper
    return decorator
    