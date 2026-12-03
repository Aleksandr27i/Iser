"""
domain/entities/character.py — Доменная сущность персонажа ISER.
Содержит чистую бизнес-логику игрока, инкапсулируя правила валидации здоровья, 
опыта, смертности (permadeath) и изменения игровых параметров.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Character:
    """
    Чистая доменная модель персонажа (Domain Entity).
    Не содержит зависимостей от ORM (SQLAlchemy) или внешних библиотек ввода-вывода.
    """
    id: int
    user_id: int
    name: str
    gender: str
    life_path: str
    
    # Игровые параметры и характеристики
    level: int = 1
    experience: int = 0
    health: int = 100
    max_health: int = 100
    satiety: int = 100
    max_satiety: int = 100
    
    # Финансы
    cash: int = 1000
    bank_balance: int = 0
    
    # Состояние
    is_alive: bool = True
    is_admin: bool = False
    faction_name: Optional[str] = None
    
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def take_damage(self, amount: int) -> None:
        """
        Наносит урон персонажу. Если здоровье падает до 0 или ниже, 
        срабатывает механика пермадета (постоянной смерти).
        """
        if not self.is_alive:
            return

        self.health = max(0, self.health - amount)
        if self.health == 0:
            self.die()

    def heal(self, amount: int) -> None:
        """
        Восстанавливает здоровье персонажу, не превышая максимум.
        Мертвый персонаж не может исцелиться.
        """
        if not self.is_alive:
            return

        self.health = min(self.max_health, self.health + amount)

    def modify_satiety(self, amount: int) -> None:
        """
        Изменяет показатель сытости (корректирует голод).
        """
        if not self.is_alive:
            return

        self.satiety = max(0, min(self.max_satiety, self.satiety + amount))

    def add_experience(self, amount: int) -> bool:
        """
        Добавляет опыт персонажу. Возвращает True, если произошел переход на новый уровень.
        """
        if not self.is_alive or amount <= 0:
            return False

        self.experience += amount
        # Простейшая формула расчета порога уровня: уровень * 1000 очков опыта
        required_exp = self.level * 1000

        if self.experience >= required_exp:
            self.experience -= required_exp
            self.level += 1
            return True

        return False

    def add_cash(self, amount: int) -> None:
        """Пополняет наличный баланс персонажа."""
        if amount > 0:
            self.cash += amount

    def remove_cash(self, amount: int) -> bool:
        """
        Списывает наличные средства. Возвращает True, если операция успешна, 
        и False, если у игрока недостаточно денег.
        """
        if amount <= 0:
            return False
        
        if self.cash >= amount:
            self.cash -= amount
            return True
        return False

    def die(self) -> None:
        """Активирует статус пермадета (смерть персонажа)."""
        self.is_alive = False
        self.health = 0
        