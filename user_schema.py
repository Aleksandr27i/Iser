"""
iser/database/schemas/user_schema.py — Схемы уровня базы данных (Database Schemas) для пользователей ISER.

Обеспечивает строгую валидацию, типизацию и сериализацию:
1. JSONB-структур пользовательских настроек интерфейса (Bot + Telegram Mini App).
2. JSONB-структур безопасности, антифрод-телеметрии и аудита блокировок.
3. Контрактов маппинга строк таблицы `users` (SQLAlchemy 2.0 ORM <-> Repository Layer).
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserRoleEnum(str, Enum):
    """Системные роли учетной записи на уровне платформы ISER."""
    PLAYER = "player"
    TESTER = "tester"
    MODERATOR = "moderator"
    GAME_MASTER = "game_master"
    ADMIN = "admin"


class UIThemeEnum(str, Enum):
    """Поддерживаемые темы оформления интерфейса Telegram Mini App."""
    SYSTEM = "system"
    DARK_INDUSTRIAL = "dark_industrial"
    CYBER_GOLD = "cyber_gold"
    MINIMAL_LIGHT = "minimal_light"


class UserSettingsJSONSchema(BaseModel):
    """
    Схема валидации JSONB-колонки `settings` в таблице `users`.
    Хранит персонализированные настройки взаимодействия с Telegram-ботом и Mini App.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    # Уведомления в Telegram-боте
    notify_p2p_transfers: bool = Field(
        default=True,
        description="Отправлять ли уведомление при получении денежного перевода от другого игрока.",
    )
    notify_world_events: bool = Field(
        default=True,
        description="Уведомлять о смене игровых сезонов, глобальных событиях и выбросах.",
    )
    notify_character_aging: bool = Field(
        default=True,
        description="Уведомлять о наступлении нового игрового года и изменении возраста персонажа.",
    )
    notify_combat_alerts: bool = Field(
        default=True,
        description="Срочные уведомления при нападении или критическом снижении здоровья.",
    )

    # Настройки отображения Telegram Mini App
    ui_theme: UIThemeEnum = Field(
        default=UIThemeEnum.DARK_INDUSTRIAL,
        description="Выбранная цветовая тема в Telegram Mini App.",
    )
    compact_chat_mode: bool = Field(
        default=False,
        description="Использовать сокращенные текстовые карточки в ответах Telegram-бота.",
    )
    enable_haptic_feedback: bool = Field(
        default=True,
        description="Включить виброотклик (Telegram WebApp HapticFeedback) при действиях в Mini App.",
    )
    enable_sound_effects: bool = Field(
        default=True,
        description="Включить звуковое сопровождение интерфейса в Mini App.",
    )

    # Настройки приватности
    hide_online_status: bool = Field(
        default=False,
        description="Скрывать время последней активности от других игроков в поиске.",
    )
    allow_direct_p2p_transfers: bool = Field(
        default=True,
        description="Разрешать входящие P2P-переводы от игроков вне списка друзей/клана.",
    )


class UserSecurityMetadataJSONSchema(BaseModel):
    """
    Схема валидации JSONB-колонки `security_metadata` в таблице `users`.
    Используется подсистемой AntiFraudService и модерацией для аудита учетной записи.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    last_login_at: Optional[datetime] = Field(
        default=None,
        description="Временная метка (UTC) последней авторизации в боте или Mini App.",
    )
    last_webapp_auth_at: Optional[datetime] = Field(
        default=None,
        description="Временная метка (UTC) последней валидации Telegram WebApp initData.",
    )
    last_known_ip: Optional[str] = Field(
        default=None,
        max_length=45,
        description="Последний зафиксированный IPv4/IPv6 адрес при обращении к REST API Mini App.",
    )
    last_client_platform: Optional[str] = Field(
        default=None,
        max_length=32,
        description="Платформа клиента Telegram (tdesktop, android, ios, web, macos).",
    )
    fraud_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Накопленный коэффициент риска мошенничества от 0.0 до 1.0.",
    )
    fraud_flags_count: int = Field(
        default=0,
        ge=0,
        description="Общее количество срабатываний правил AntiFraudService на аккаунте.",
    )
    ban_reason: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Причина блокировки учетной записи (если is_blocked=True).",
    )
    banned_until: Optional[datetime] = Field(
        default=None,
        description="Дата окончания временной блокировки (None при перманентном бане).",
    )
    banned_by_admin_id: Optional[int] = Field(
        default=None,
        description="Внутренний ID модератора/администратора, выдавшего блокировку.",
    )
    notes: List[str] = Field(
        default_factory=list,
        description="Служебные пометки модераторов и автоматических триггеров безопасности.",
    )


class UserPersistenceSchema(BaseModel):
    """
    Полная схема чтения записи пользователя из таблицы `users` PostgreSQL.
    Используется репозиториями для валидации данных, извлеченных из ORM-модели `UserModel`.
    """
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int = Field(..., gt=0, description="Внутренний суррогатный первичный ключ пользователя.")
    telegram_id: int = Field(..., gt=0, description="Уникальный числовой идентификатор пользователя в Telegram.")
    username: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Публичный @username в Telegram (без символа @).",
    )
    first_name: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Имя пользователя в профиле Telegram.",
    )
    last_name: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Фамилия пользователя в профиле Telegram.",
    )
    language_code: str = Field(
        default="ru",
        min_length=2,
        max_length=8,
        description="Код языка интерфейса (ISO 639-1).",
    )
    role: UserRoleEnum = Field(
        default=UserRoleEnum.PLAYER,
        description="Системная роль пользователя в проекте ISER.",
    )
    is_premium: bool = Field(
        default=False,
        description="Наличие статуса Telegram Premium на момент последнего обновления.",
    )
    is_blocked: bool = Field(
        default=False,
        description="Флаг активной блокировки доступа к игре.",
    )
    active_character_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="ID текущего выбранного активного персонажа игрока.",
    )
    referral_code: Optional[str] = Field(
        default=None,
        max_length=32,
        description="Уникальный реферальный код пользователя для приглашения друзей.",
    )
    referred_by_user_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="ID пользователя, по чьей реферальной ссылке зарегистрировался игрок.",
    )
    settings: UserSettingsJSONSchema = Field(
        default_factory=UserSettingsJSONSchema,
        description="Десериализованный объект пользовательских настроек из JSONB.",
    )
    security_metadata: UserSecurityMetadataJSONSchema = Field(
        default_factory=UserSecurityMetadataJSONSchema,
        description="Десериализованный объект метаданных безопасности из JSONB.",
    )
    created_at: datetime = Field(..., description="Дата и время первичной регистрации в БД (UTC).")
    updated_at: datetime = Field(..., description="Дата и время последнего обновления записи (UTC).")

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: Optional[str]) -> Optional[str]:
        """Очищает @username от ведущего символа '@' и пробелов."""
        if value is None:
            return None
        cleaned = value.strip().lstrip("@")
        return cleaned if cleaned else None


class UserCreatePersistenceSchema(BaseModel):
    """
    Схема валидации данных перед созданием новой записи в таблице `users`.
    """
    model_config = ConfigDict(extra="forbid")

    telegram_id: int = Field(..., gt=0, description="Telegram User ID.")
    username: Optional[str] = Field(default=None, max_length=64)
    first_name: Optional[str] = Field(default=None, max_length=128)
    last_name: Optional[str] = Field(default=None, max_length=128)
    language_code: str = Field(default="ru", min_length=2, max_length=8)
    role: UserRoleEnum = Field(default=UserRoleEnum.PLAYER)
    is_premium: bool = Field(default=False)
    referral_code: Optional[str] = Field(default=None, max_length=32)
    referred_by_user_id: Optional[int] = Field(default=None, gt=0)
    settings: UserSettingsJSONSchema = Field(default_factory=UserSettingsJSONSchema)
    security_metadata: UserSecurityMetadataJSONSchema = Field(default_factory=UserSecurityMetadataJSONSchema)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip().lstrip("@")
        return cleaned if cleaned else None

    def to_orm_dict(self) -> Dict[str, Any]:
        """Преобразует схему в словарь с сериализованными JSONB-полями для передачи в UserModel."""
        data = self.model_dump()
        data["role"] = self.role.value
        data["settings"] = self.settings.model_dump(mode="json")
        data["security_metadata"] = self.security_metadata.model_dump(mode="json")
        return data


class UserUpdatePersistenceSchema(BaseModel):
    """
    Схема валидации частичного обновления записи пользователя в таблице `users`.
    """
    model_config = ConfigDict(extra="forbid")

    username: Optional[str] = Field(default=None, max_length=64)
    first_name: Optional[str] = Field(default=None, max_length=128)
    last_name: Optional[str] = Field(default=None, max_length=128)
    language_code: Optional[str] = Field(default=None, min_length=2, max_length=8)
    role: Optional[UserRoleEnum] = None
    is_premium: Optional[bool] = None
    is_blocked: Optional[bool] = None
    active_character_id: Optional[int] = Field(default=None, gt=0)
    settings: Optional[UserSettingsJSONSchema] = None
    security_metadata: Optional[UserSecurityMetadataJSONSchema] = None

    def to_orm_update_dict(self) -> Dict[str, Any]:
        """Возвращает только явно переданные поля для выполнения частичного UPDATE в SQLAlchemy."""
        raw = self.model_dump(exclude_unset=True)
        if "role" in raw and isinstance(raw["role"], UserRoleEnum):
            raw["role"] = raw["role"].value
        if "settings" in raw and self.settings is not None:
            raw["settings"] = self.settings.model_dump(mode="json")
        if "security_metadata" in raw and self.security_metadata is not None:
            raw["security_metadata"] = self.security_metadata.model_dump(mode="json")
        return raw
        