"""
core/exceptions.py — Системные и доменные исключения проекта ISER.
Содержит полную иерархию ошибок: от ошибок базы данных и сетевых сбоев 
до нарушений бизнес-правил механик (недостаток денег, невалидный возраст, 
недостаток прав администратора и т.д.).
"""

from typing import Optional, Dict, Any
from constants import Messages


class IserBaseException(Exception):
    """
    Базовый класс для всех исключений в проекте ISER.
    Каждое исключение содержит читаемый код ошибки, внутреннее техническое сообщение 
    и сообщение, безопасное для показа пользователю в Telegram.
    """

    default_message: str = "Произошла непредвиденная системная ошибка."
    default_user_message: str = "⚠️ Произошла внутренняя ошибка системы. Попробуйте позже."
    default_error_code: str = "INTERNAL_SERVER_ERROR"

    def __init__(
        self,
        message: Optional[str] = None,
        user_message: Optional[str] = None,
        error_code: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None
    ) -> None:
        self.message: str = message or self.default_message
        self.user_message: str = user_message or self.default_user_message
        self.error_code: str = error_code or self.default_error_code
        self.payload: Dict[str, Any] = payload or {}
        
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """
        Сериализует исключение в словарь для логирования или API ответов.
        """
        return {
            "error_code": self.error_code,
            "message": self.message,
            "user_message": self.user_message,
            "payload": self.payload
        }


# =====================================================================
# 1. СИСТЕМНЫЕ И ИНФРАСТРУКТУРНЫЕ ОШИБКИ (Infrastructure Layer)
# =====================================================================

class InfrastructureError(IserBaseException):
    """Базовое исключение для ошибок инфраструктуры (БД, Redis, сеть)."""
    default_message = "Ошибка инфраструктурного слоя."
    default_error_code = "INFRASTRUCTURE_ERROR"


class DatabaseError(InfrastructureError):
    """Возникает при сбоях обращения к PostgreSQL или таймаутах сессии."""
    default_message = "Ошибка при выполнении операции с базой данных."
    default_user_message = Messages.DATABASE_ERROR
    default_error_code = "DATABASE_ERROR"


class CacheError(InfrastructureError):
    """Возникает при ошибках взаимодействия с Redis."""
    default_message = "Ошибка при работе с кэшем Redis."
    default_error_code = "CACHE_ERROR"


class EventBusError(InfrastructureError):
    """Возникает при сбое доставки или публикации события в EventBus."""
    default_message = "Ошибка при доставке события в шине событий."
    default_error_code = "EVENT_BUS_ERROR"


class SystemConfigurationError(InfrastructureError):
    """Возникает при некорректных параметрах в config.py или .env."""
    default_message = "Критическая ошибка конфигурации приложения."
    default_error_code = "CONFIG_ERROR"


# =====================================================================
# 2. ОШИБКИ БЕЗОПАСНОСТИ И ДОСТУПА (Security & Authorization)
# =====================================================================

class AuthorizationError(IserBaseException):
    """Возникает при попытке выполнения действия без требуемых прав."""
    default_message = "Отказано в доступе. Недостаточно прав."
    default_user_message = Messages.ACCESS_DENIED
    default_error_code = "ACCESS_DENIED"


class InsufficientAdminRankError(AuthorizationError):
    """Возникает, если ранг администратора ниже требуемого для команды."""
    default_message = "Административный ранг пользователя ниже требуемого уровня."
    default_error_code = "INSUFFICIENT_ADMIN_RANK"

    def __init__(self, required_rank: int, actual_rank: int, **kwargs: Any) -> None:
        user_msg = f"❌ Для выполнения действия требуется ранг {required_rank}+. Ваш ранг: {actual_rank}."
        super().__init__(
            message=f"Required admin rank {required_rank}, but user has {actual_rank}.",
            user_message=user_msg,
            payload={"required_rank": required_rank, "actual_rank": actual_rank},
            **kwargs
        )


class BannedUserError(AuthorizationError):
    """Возникает, если заблокированный пользователь пытается совершить действие."""
    default_message = "Пользователь заблокирован в системе."
    default_user_message = "🚫 Ваш аккаунт заблокирован администрацией."
    default_error_code = "USER_BANNED"


# =====================================================================
# 3. ДОМЕННЫЕ И ИГРОВЫЕ ОШИБКИ (Domain Layer & Business Rules)
# =====================================================================

class GameLogicError(IserBaseException):
    """Базовое исключение для нарушений игровых правил и механик."""
    default_message = "Нарушение игровой логики."
    default_user_message = "⚠️ Невозможно выполнить действие по правилам игры."
    default_error_code = "GAME_LOGIC_ERROR"


class CharacterNotFoundError(GameLogicError):
    """Возникает, если персонаж не найден в базе данных."""
    default_message = "Персонаж пользователя не найден."
    default_user_message = Messages.CHARACTER_NOT_FOUND
    default_error_code = "CHARACTER_NOT_FOUND"


class CharacterAlreadyExistsError(GameLogicError):
    """Возникает при попытке повторного создания персонажа."""
    default_message = "У пользователя уже создан персонаж."
    default_user_message = "👤 У вас уже есть активный персонаж в игре."
    default_error_code = "CHARACTER_ALREADY_EXISTS"


class CharacterDeadError(GameLogicError):
    """Возникает, если действия пытаются примениться к умершему персонажу."""
    default_message = "Персонаж скончался и не может совершать действия."
    default_user_message = "🪦 Ваш персонаж умер. Заведите нового персонажа через /start."
    default_error_code = "CHARACTER_DEAD"


class InsufficientFundsError(GameLogicError):
    """Возникает при нехватке денег (Iser Coin) на балансе или банковском счете."""
    default_message = "Недостаточно средств для совершения транзакции."
    default_user_message = Messages.INSUFFICIENT_FUNDS
    default_error_code = "INSUFFICIENT_FUNDS"

    def __init__(self, required_amount: float, current_balance: float, **kwargs: Any) -> None:
        super().__init__(
            message=f"Required {required_amount} IC, but current balance is {current_balance} IC.",
            user_message=f"💸 Недостаточно средств! Требуется: {required_amount:.2f} IC. Ваш баланс: {current_balance:.2f} IC.",
            payload={"required_amount": required_amount, "current_balance": current_balance},
            **kwargs
        )


class InventoryFullError(GameLogicError):
    """Возникает, если инвентарь персонажа переполнен."""
    default_message = "Слот инвентаря переполнен."
    default_user_message = "🎒 Ваш инвентарь заполнен! Освободите место для новых предметов."
    default_error_code = "INVENTORY_FULL"


class ItemNotFoundError(GameLogicError):
    """Возникает, если у персонажа нет запрашиваемого предмета."""
    default_message = "Запрашиваемый предмет не найден в инвентаре."
    default_user_message = "📦 У вас нет данного предмета."
    default_error_code = "ITEM_NOT_FOUND"


class BusinessLimitReachedError(GameLogicError):
    """Возникает при попытке превысить максимальное число владений бизнесами."""
    default_message = "Достигнут лимит на количество владений бизнесом."
    default_user_message = "🏢 Вы достигли лимита на владение бизнесом."
    default_error_code = "BUSINESS_LIMIT_REACHED"


# =====================================================================
# 4. ОШИБКИ ВАЛИДАЦИИ И ВВОДА (Validation Layer)
# =====================================================================

class ValidationError(IserBaseException):
    """Возникает при передаче невалидных аргументов или пользовательского ввода."""
    default_message = "Ошибка валидации входных данных."
    default_user_message = "❌ Введены некорректные данные. Проверьте правильность и повторите попытку."
    default_error_code = "VALIDATION_ERROR"


class InvalidCharacterNameError(ValidationError):
    """Возникает при невалидном имени или фамилии персонажа."""
    default_message = "Недопустимое имя персонажа."
    default_user_message = "📝 Имя персонажа содержит недопустимые символы или не подходит по длине."
    default_error_code = "INVALID_CHARACTER_NAME"


class FeatureNotImplementedError(IserBaseException):
    """Заглушка для функций, находящихся в процессе разработки."""
    default_message = "Запрашиваемый функционал находится в разработке."
    default_user_message = "🚧 Этот раздел или функция находятся в разработке."
    default_error_code = "FEATURE_NOT_IMPLEMENTED"
    