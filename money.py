"""
domain/value_objects/money.py — Объект-значение денежных средств (Money Value Object) в ISER.
Гарантирует целостность финансовых операций, защищает от отрицательных значений 
и переполнений, обеспечивает immutability и корректную арифметику.
"""

from dataclasses import dataclass
from typing import Self


class InsufficientFundsError(ValueError):
    """Исключение, вызываемое при попытке списать больше средств, чем доступно."""
    pass


class InvalidMoneyOperationError(TypeError):
    """Исключение при попытке выполнить арифметическую операцию с некорректным типом."""
    pass


@dataclass(frozen=True, slots=True)
class Money:
    """
    Неизменяемый (Immutable) объект-значение денежной суммы.
    Хранит значение в целых единицах (копейки/центы/минимальный номинал), 
    чтобы исключить погрешности с плавающей точкой (float).
    """
    amount: int
    currency: str = "USD"

    def __post_init__(self) -> None:
        """Валидация суммы при создании объекта."""
        if not isinstance(self.amount, int):
            raise InvalidMoneyOperationError("Сумма денег должна быть целым числом (int).")
        if self.amount < 0:
            raise ValueError(f"Сумма денег не может быть отрицательной: {self.amount}")

    @classmethod
    def zero(cls, currency: str = "USD") -> Self:
        """Создает объект с нулевым балансом."""
        return cls(amount=0, currency=currency)

    def add(self, other: Self) -> Self:
        """Складывает две денежные суммы одинаковой валюты."""
        self._ensure_same_currency(other)
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def subtract(self, other: Self) -> Self:
        """Вычитает денежную сумму. Выбрасывает исключение при нехватке средств."""
        self._ensure_same_currency(other)
        if self.amount < other.amount:
            raise InsufficientFundsError(
                f"Недостаточно средств: доступно {self.amount}, требуется {other.amount}"
            )
        return Money(amount=self.amount - other.amount, currency=self.currency)

    def multiply(self, factor: float | int) -> Self:
        """Умножает денежную сумму на множитель (с округлением до ближайшего целого)."""
        if factor < 0:
            raise ValueError("Множитель не может быть отрицательным.")
        new_amount = round(self.amount * factor)
        return Money(amount=new_amount, currency=self.currency)

    def is_zero(self) -> bool:
        """Проверяет, равна ли сумма нулю."""
        return self.amount == 0

    def _ensure_same_currency(self, other: Self) -> None:
        """Проверяет совпадение валют при выполнении операций."""
        if not isinstance(other, Money):
            raise InvalidMoneyOperationError(f"Операция невозможна с типом {type(other)}")
        if self.currency != other.currency:
            raise ValueError(
                f"Нельзя выполнять операции с разными валютами: {self.currency} и {other.currency}"
            )

    # Перегрузка стандартных операторов Python для удобного использования
    def __add__(self, other: Self) -> Self:
        return self.add(other)

    def __sub__(self, other: Self) -> Self:
        return self.subtract(other)

    def __mul__(self, factor: float | int) -> Self:
        return self.multiply(factor)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return False
        return self.amount == other.amount and self.currency == other.currency

    def __lt__(self, other: Self) -> bool:
        self._ensure_same_currency(other)
        return self.amount < other.amount

    def __le__(self, other: Self) -> bool:
        self._ensure_same_currency(other)
        return self.amount <= other.amount

    def __gt__(self, other: Self) -> bool:
        self._ensure_same_currency(other)
        return self.amount > other.amount

    def __ge__(self, other: Self) -> bool:
        self._ensure_same_currency(other)
        return self.amount >= other.amount

    def __str__(self) -> str:
        return f"${self.amount:,}"
        