"""
domain/value_objects/__init__.py — Модуль инициализации и экспорта доменных Value Objects.
Экспортирует неизменяемые типы данных и структуры домена ISER.
"""

from domain.value_objects.money import Money
from domain.value_objects.stats import CharacterStats

__all__ = [
    "Money",
    "CharacterStats",
]
