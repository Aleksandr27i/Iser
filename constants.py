"""
constants.py — Системные константы и префиксы проекта ISER.
Содержит технические константы, префиксы callback-запросов, 
ограничения и стандартные сообщения системы.
"""

class CallbackPrefix:
    """
    Префиксы для маршрутизации Telegram Callback Query (инлайн-кнопок).
    Позволяют быстро и безопасно обрабатывать нажатия в хендлерах.
    """
    PROFILE = "profile"
    BANK = "bank"
    BUSINESS = "business"
    EDUCATION = "education"
    INVENTORY = "inventory"
    MARKET = "market"
    PROPERTY = "property"
    FAMILY = "family"
    SETTINGS = "settings"
    ADMIN = "admin"


class Limits:
    """
    Технические ограничения и лимиты игрового мира.
    """
    MIN_CHARACTER_NAME_LENGTH: int = 2
    MAX_CHARACTER_NAME_LENGTH: int = 30
    DEFAULT_PAGINATION_LIMIT: int = 10
    MAX_INVENTORY_SLOTS: int = 50
    MAX_ACTIVE_BUSINESSES_PER_CHARACTER: int = 5


class Messages:
    """
    Стандартные системные тексты и сообщения для пользователей.
    """
    ACCESS_DENIED: str = "❌ У вас нет прав для выполнения этой команды или доступа к этому разделу."
    DATABASE_ERROR: str = "⚠️ Произошла ошибка при обращении к базе данных. Пожалуйста, повторите попытку позже."
    ACTION_CANCELLED: str = "🚫 Действие было отменено."
    CHARACTER_NOT_FOUND: str = "👤 Ваш персонаж не найден в системе. Введите /start для создания персонажа."
    INSUFFICIENT_FUNDS: str = "💸 Недостаточно средств на счёте для совершения операции."


class OperationStatus:
    """
    Статусы выполнения внутренних сервисных операций.
    """
    SUCCESS = "success"
    ERROR = "error"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    