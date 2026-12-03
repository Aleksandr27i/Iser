"""
iser/database/schemas/character_schema.py — Схемы уровня базы данных (Database Schemas) для персонажей ISER.

Обеспечивает строгую валидацию, типизацию и сериализацию:
1. JSONB-структур ролевых атрибутов (SPECIAL / RPG-характеристики и очки прокачки).
2. JSONB-структур игровой статистики и достижений персонажа.
3. JSONB-структур слотов инвентаря, экипировки и активных временных эффектов (баффов/дебаффов).
4. Контрактов маппинга строк таблицы `characters` (SQLAlchemy 2.0 ORM <-> Repository Layer).
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LifePathEnum(str, Enum):
    """Доступные жизненные пути (классы/происхождение) персонажа в мире ISER."""
    NOMAD = "nomad"               # Кочевник пустошей (выживание, мобильность, разведка)
    CORPORATE = "corporate"       # Корпорат Синдиката (финансы, торговля, связи)
    STREET_KID = "street_kid"     # Дитя улиц (скрытность, криминал, ближний бой)
    TECH_SCAVENGER = "scavenger"  # Техно-старатель (крафт, инженерия, ремонт)
    MEDIC = "medic"               # Полевой медик (лечение, биохимия, поддержка)


class HealthStatusEnum(str, Enum):
    """Физиологическое состояние здоровья персонажа."""
    HEALTHY = "healthy"           # Здоров (100% - 75% HP)
    INJURED = "injured"           # Ранен (74% - 30% HP)
    CRITICAL = "critical"         # Критическое состояние (29% - 1% HP)
    UNCONSCIOUS = "unconscious"   # Без сознания (0% HP, требуется реанимация)
    DEAD = "dead"                 # Мертв (пермадет / окончание цикла жизни)


class EquipmentSlotEnum(str, Enum):
    """Слоты экипировки персонажа."""
    HEAD = "head"
    TORSO = "torso"
    LEGS = "legs"
    FEET = "feet"
    HANDS = "hands"
    MAIN_HAND = "main_hand"
    OFF_HAND = "off_hand"
    BACKPACK = "backpack"
    ACCESSORY_1 = "accessory_1"
    ACCESSORY_2 = "accessory_2"


class CharacterAttributesJSONSchema(BaseModel):
    """
    Схема валидации JSONB-колонки `attributes` в таблице `characters`.
    Хранит базовые ролевые характеристики персонажа и свободные очки развития.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    strength: int = Field(default=5, ge=1, le=100, description="Сила: урон в ближнем бою и переносимый вес.")
    agility: int = Field(default=5, ge=1, le=100, description="Ловкость: уклонение, инициатива и скорость перемещения.")
    endurance: int = Field(default=5, ge=1, le=100, description="Выносливость: запас здоровья, стамины и сопротивляемость.")
    intelligence: int = Field(default=5, ge=1, le=100, description="Интеллект: скорость изучения навыков, крафт и взлом.")
    perception: int = Field(default=5, ge=1, le=100, description="Восприятие: точность стрельбы и поиск редкого лута.")
    charisma: int = Field(default=5, ge=1, le=100, description="Харизма: скидки у торговцев, налоги и влияние в фракциях.")
    luck: int = Field(default=5, ge=1, le=100, description="Удача: шанс критического удара и редких событий.")

    unspent_points: int = Field(
        default=0,
        ge=0,
        description="Количество нераспределенных очков характеристик, полученных за уровни.",
    )


class CharacterStatsJSONSchema(BaseModel):
    """
    Схема валидации JSONB-колонки `statistics` в таблице `characters`.
    Накапливает аналитическую и игровую статистику за всю жизнь персонажа.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    monsters_killed: int = Field(default=0, ge=0, description="Всего побеждено PvE-противников.")
    pvp_wins: int = Field(default=0, ge=0, description="Количество побед в PvP-дуэлях и стычках.")
    pvp_losses: int = Field(default=0, ge=0, description="Количество поражений в PvP.")
    deaths_count: int = Field(default=0, ge=0, description="Количество критических ранений / потерь сознания.")
    quests_completed: int = Field(default=0, ge=0, description="Всего выполнено сюжетных и ежедневных заданий.")
    zones_discovered: int = Field(default=1, ge=1, description="Количество открытых игровых локаций.")
    distance_traveled: int = Field(default=0, ge=0, description="Суммарное количество пройденных клеток карты.")
    items_crafted: int = Field(default=0, ge=0, description="Количество созданных предметов.")
    total_money_earned: int = Field(default=0, ge=0, description="Суммарный доход персонажа за все время.")
    total_money_spent: int = Field(default=0, ge=0, description="Суммарные расходы персонажа за все время.")
    total_taxes_paid: int = Field(default=0, ge=0, description="Сумма уплаченных системных налогов и комиссий.")
    playtime_minutes: int = Field(default=0, ge=0, description="Общее активное время в игре (в минутах).")


class CharacterInventorySlotJSONSchema(BaseModel):
    """
    Схема одного слота инвентаря или экипировки внутри JSONB-колонки `inventory`.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    slot_index: int = Field(..., ge=0, description="Порядковый номер ячейки в рюкзаке.")
    item_id: str = Field(..., min_length=1, max_length=64, description="Системный идентификатор предмета.")
    instance_uuid: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Уникальный UUID экземпляра предмета (для нестекуемой экипировки с прочностью).",
    )
    quantity: int = Field(default=1, ge=1, le=999_999, description="Количество предметов в стопке.")
    durability: Optional[int] = Field(default=None, ge=0, description="Текущая прочность предмета.")
    max_durability: Optional[int] = Field(default=None, ge=1, description="Максимальная прочность предмета.")
    is_equipped: bool = Field(default=False, description="Надет ли предмет в данный момент на персонажа.")
    equipped_slot: Optional[EquipmentSlotEnum] = Field(
        default=None,
        description="Слот экипировки, если is_equipped=True.",
    )
    custom_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Дополнительные модификаторы предмета (заточка, гравировка, создатель).",
    )

    @model_validator(mode="after")
    def validate_equipped_consistency(self) -> "CharacterInventorySlotJSONSchema":
        """Проверяет согласованность флага экипировки и указанного слота."""
        if self.is_equipped and self.equipped_slot is None:
            raise ValueError("Если предмет отмечен как экипированный (is_equipped=True), необходимо указать equipped_slot.")
        if not self.is_equipped and self.equipped_slot is not None:
            self.equipped_slot = None
        return self


class CharacterActiveEffectJSONSchema(BaseModel):
    """
    Схема активного баффа, дебаффа или состояния внутри JSONB-колонки `active_effects`.
    """
    model_config = ConfigDict(extra="ignore", validate_assignment=True)

    effect_id: str = Field(..., min_length=1, max_length=64, description="Системный код эффекта (например, buff_well_fed).")
    name: str = Field(..., min_length=1, max_length=128, description="Отображаемое название эффекта.")
    source: str = Field(default="system", max_length=64, description="Источник эффекта (consumable, skill, zone, weather).")
    is_debuff: bool = Field(default=False, description="True, если эффект отрицательный.")
    stacks: int = Field(default=1, ge=1, le=99, description="Количество стаков эффекта.")
    modifiers: Dict[str, float] = Field(
        default_factory=dict,
        description="Словарь модификаторов характеристик (например, {'strength': 2, 'stamina_regen': 1.25}).",
    )
    applied_at_real: datetime = Field(..., description="Реальное время (UTC) наложения эффекта.")
    expires_at_real: Optional[datetime] = Field(
        default=None,
        description="Реальное время (UTC) истечения эффекта (None для постоянных пассивных эффектов).",
    )
    expires_at_game_day: Optional[int] = Field(
        default=None,
        ge=1,
        description="Игровой день истечения эффекта по шкале GameTimeService.",
    )


class CharacterPersistenceSchema(BaseModel):
    """
    Полная схема чтения записи персонажа из таблицы `characters` PostgreSQL.
    Используется репозиториями для валидации данных, извлеченных из ORM-модели `CharacterModel`.
    """
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int = Field(..., gt=0, description="Уникальный ID персонажа.")
    user_id: int = Field(..., gt=0, description="Внешний ключ на таблицу `users` (владелец персонажа).")
    name: str = Field(..., min_length=3, max_length=32, description="Уникальное игровое имя персонажа.")
    life_path: LifePathEnum = Field(..., description="Выбранный жизненный путь / класс персонажа.")
    gender: str = Field(default="unspecified", max_length=16, description="Пол персонажа.")

    # Уровень, опыт и возраст (связка с GameTimeService)
    level: int = Field(default=1, ge=1, le=1000, description="Текущий уровень персонажа.")
    experience: int = Field(default=0, ge=0, description="Текущий накопленный опыт (XP).")
    age_years: int = Field(default=18, ge=16, le=150, description="Игровой возраст персонажа в годах.")
    birth_game_day: int = Field(default=1, ge=1, description="Игровой день создания/рождения персонажа.")

    # Жизненные показатели
    health: int = Field(default=100, ge=0, description="Текущие очки здоровья (HP).")
    max_health: int = Field(default=100, ge=1, description="Максимальные очки здоровья (HP).")
    stamina: int = Field(default=100, ge=0, description="Текущая выносливость (SP).")
    max_stamina: int = Field(default=100, ge=1, description="Максимальная выносливость (SP).")
    hunger: int = Field(default=100, ge=0, le=100, description="Уровень сытости (0 - голодание, 100 - сыт).")
    thirst: int = Field(default=100, ge=0, le=100, description="Уровень гидратации (0 - обезвоживание, 100 - норма).")
    health_status: HealthStatusEnum = Field(
        default=HealthStatusEnum.HEALTHY,
        description="Текущий статус здоровья.",
    )
    is_alive: bool = Field(default=True, description="Флаг жизни персонажа (False при пермадете).")

    # Экономика (Value Objects)
    cash: int = Field(default=0, ge=0, description="Наличные средства в кошельке персонажа.")
    bank: int = Field(default=0, ge=0, description="Денежные средства на защищенном банковском счете.")

    # Позиционирование в игровом мире
    coord_x: int = Field(default=0, description="Координата X на глобальной карте.")
    coord_y: int = Field(default=0, description="Координата Y на глобальной карте.")
    zone_id: str = Field(default="starter_hub", max_length=64, description="Идентификатор текущей локации.")

    # Структурированные JSONB-поля
    attributes: CharacterAttributesJSONSchema = Field(
        default_factory=CharacterAttributesJSONSchema,
        description="Десериализованные ролевые атрибуты из JSONB.",
    )
    statistics: CharacterStatsJSONSchema = Field(
        default_factory=CharacterStatsJSONSchema,
        description="Десериализованная статистика персонажа из JSONB.",
    )
    inventory: List[CharacterInventorySlotJSONSchema] = Field(
        default_factory=list,
        description="Десериализованный список слотов инвентаря из JSONB.",
    )
    active_effects: List[CharacterActiveEffectJSONSchema] = Field(
        default_factory=list,
        description="Десериализованный список активных баффов/дебаффов из JSONB.",
    )

    # Временные метки
    last_action_at: Optional[datetime] = Field(
        default=None,
        description="Время последнего игрового действия (для расчета регенерации и антифрода).",
    )
    created_at: datetime = Field(..., description="Дата и время создания персонажа (UTC).")
    updated_at: datetime = Field(..., description="Дата и время последнего обновления записи (UTC).")

    @field_validator("name", mode="before")
    @classmethod
    def normalize_character_name(cls, value: str) -> str:
        """Удаляет лишние пробелы по краям имени персонажа."""
        return value.strip()


class CharacterCreatePersistenceSchema(BaseModel):
    """
    Схема валидации данных перед созданием новой записи в таблице `characters`.
    """
    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=3, max_length=32)
    life_path: LifePathEnum
    gender: str = Field(default="unspecified", max_length=16)
    birth_game_day: int = Field(default=1, ge=1)

    health: int = Field(default=100, ge=1)
    max_health: int = Field(default=100, ge=1)
    stamina: int = Field(default=100, ge=0)
    max_stamina: int = Field(default=100, ge=1)

    cash: int = Field(default=100, ge=0)
    bank: int = Field(default=0, ge=0)

    coord_x: int = Field(default=0)
    coord_y: int = Field(default=0)
    zone_id: str = Field(default="starter_hub", max_length=64)

    attributes: CharacterAttributesJSONSchema = Field(default_factory=CharacterAttributesJSONSchema)
    statistics: CharacterStatsJSONSchema = Field(default_factory=CharacterStatsJSONSchema)
    inventory: List[CharacterInventorySlotJSONSchema] = Field(default_factory=list)
    active_effects: List[CharacterActiveEffectJSONSchema] = Field(default_factory=list)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return value.strip()

    def to_orm_dict(self) -> Dict[str, Any]:
        """Преобразует схему в словарь с сериализованными JSONB-полями для передачи в CharacterModel."""
        data = self.model_dump()
        data["life_path"] = self.life_path.value
        data["health_status"] = HealthStatusEnum.HEALTHY.value
        data["is_alive"] = True
        data["attributes"] = self.attributes.model_dump(mode="json")
        data["statistics"] = self.statistics.model_dump(mode="json")
        data["inventory"] = [slot.model_dump(mode="json") for slot in self.inventory]
        data["active_effects"] = [effect.model_dump(mode="json") for effect in self.active_effects]
        return data


class CharacterUpdatePersistenceSchema(BaseModel):
    """
    Схема валидации частичного или полного сохранения состояния персонажа в таблицу `characters`.
    """
    model_config = ConfigDict(extra="forbid")

    level: Optional[int] = Field(default=None, ge=1, le=1000)
    experience: Optional[int] = Field(default=None, ge=0)
    age_years: Optional[int] = Field(default=None, ge=16, le=150)

    health: Optional[int] = Field(default=None, ge=0)
    max_health: Optional[int] = Field(default=None, ge=1)
    stamina: Optional[int] = Field(default=None, ge=0)
    max_stamina: Optional[int] = Field(default=None, ge=1)
    hunger: Optional[int] = Field(default=None, ge=0, le=100)
    thirst: Optional[int] = Field(default=None, ge=0, le=100)
    health_status: Optional[HealthStatusEnum] = None
    is_alive: Optional[bool] = None

    cash: Optional[int] = Field(default=None, ge=0)
    bank: Optional[int] = Field(default=None, ge=0)

    coord_x: Optional[int] = None
    coord_y: Optional[int] = None
    zone_id: Optional[str] = Field(default=None, max_length=64)

    attributes: Optional[CharacterAttributesJSONSchema] = None
    statistics: Optional[CharacterStatsJSONSchema] = None
    inventory: Optional[List[CharacterInventorySlotJSONSchema]] = None
    active_effects: Optional[List[CharacterActiveEffectJSONSchema]] = None
    last_action_at: Optional[datetime] = None

    def to_orm_update_dict(self) -> Dict[str, Any]:
        """Возвращает только измененные поля с сериализацией Enum и JSONB для SQLAlchemy UPDATE."""
        raw = self.model_dump(exclude_unset=True)
        if "health_status" in raw and isinstance(raw["health_status"], HealthStatusEnum):
            raw["health_status"] = raw["health_status"].value
        if "attributes" in raw and self.attributes is not None:
            raw["attributes"] = self.attributes.model_dump(mode="json")
        if "statistics" in raw and self.statistics is not None:
            raw["statistics"] = self.statistics.model_dump(mode="json")
        if "inventory" in raw and self.inventory is not None:
            raw["inventory"] = [slot.model_dump(mode="json") for slot in self.inventory]
        if "active_effects" in raw and self.active_effects is not None:
            raw["active_effects"] = [effect.model_dump(mode="json") for effect in self.active_effects]
        return raw
        