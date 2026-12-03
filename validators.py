"""
core/validators.py — Модуль валидации данных и пользовательского ввода для проекта ISER.
Содержит комплексные валидаторы для проверки имён персонажей, денежных сумм, 
возрастов, идентификаторов и параметров бизнес-логики.
"""

import re
import logging
from typing import Optional, Union

from core.exceptions import (
    ValidationError,
    InvalidCharacterNameError,
)

logger = logging.getLogger("iser.core.validators")


class CharacterValidator:
    """
    Валидатор для проверки параметров персонажа (имя, фамилия, возраст).
    """

    # Регулярное выражение для проверки имени/фамилии: 
    # Разрешены буквы русского (кириллица) и английского (латиница) алфавитов, 
    # а также дефис (например, Анна-Мария). Первая буква обязательно заглавная.
    NAME_REGEX = re.compile(r"^[A-ZА-ЯЁ][a-zа-яё\-]{1,29}$")

    @classmethod
    def validate_name(cls, name: str, field_name: str = "Имя") -> str:
        """
        Проверяет корректность имени или фамилии персонажа.
        
        :поведение: 
        - Очищает строку от лишних пробелов по краям.
        - Проверяет длину (от 2 до 30 символов).
        - Проверяет соответствие регулярному выражению (только буквы, первая заглавная).
        
        :param name: Строка с проверяемым именем.
        :param field_name: Название поля для сообщений об ошибках.
        :return: Нормализованная строка имени.
        :raises InvalidCharacterNameError: Если имя не прошло валидацию.
        """
        if not name or not isinstance(name, str):
            logger.warning(f"Validation failed for {field_name}: input is empty or not a string.")
            raise InvalidCharacterNameError(
                message=f"{field_name} cannot be empty and must be a string.",
                user_message=f"❌ {field_name} не может быть пустым."
            )

        cleaned_name = name.strip()

        if not cls.NAME_REGEX.match(cleaned_name):
            logger.warning(f"Validation failed for {field_name} '{cleaned_name}': regex mismatch.")
            raise InvalidCharacterNameError(
                message=f"Invalid {field_name} format: '{cleaned_name}'.",
                user_message=f"❌ {field_name} '{cleaned_name}' указано неверно. Используйте только буквы (первая заглавная), длиной от 2 до 30 символов, без цифр и спецсимволов (допускается дефис)."
            )

        return cleaned_name

    @staticmethod
    def validate_age(age: int) -> int:
        """
        Проверяет корректность возраста персонажа (в игре ISER жизнь идет от 0 до 120+ лет).
        """
        if not isinstance(age, int) or age < 0 or age > 150:
            logger.warning(f"Validation failed for character age: {age}")
            raise ValidationError(
                message=f"Invalid character age: {age}. Must be between 0 and 150.",
                user_message="❌ Некорректный возраст персонажа."
            )
        return age


class EconomyValidator:
    """
    Валидатор для финансовых транзакций, балансов и сумм в Iser Coin (IC).
    """

    @staticmethod
    def validate_amount(amount: Union[int, float], min_value: float = 0.01, max_value: float = 1_000_000_000_000.0) -> float:
        """
        Проверяет сумму денежного перевода, ставки или депозита.
        """
        try:
            float_amount = float(amount)
        except (ValueError, TypeError):
            logger.warning(f"Validation failed for financial amount: {amount} (not a number)")
            raise ValidationError(
                message=f"Amount must be a numeric value, got {type(amount)}.",
                user_message="❌ Указана некорректная сумма денежных средств."
            )

        if float_amount < min_value:
            logger.warning(f"Validation failed: amount {float_amount} is less than minimum {min_value}")
            raise ValidationError(
                message=f"Amount {float_amount} is below minimum allowed ({min_value}).",
                user_message=f"❌ Сумма не может быть меньше {min_value} IC."
            )

        if float_amount > max_value:
            logger.warning(f"Validation failed: amount {float_amount} exceeds maximum limit {max_value}")
            raise ValidationError(
                message=f"Amount {float_amount} exceeds maximum allowed ({max_value}).",
                user_message="❌ Превышен максимально допустимый лимит суммы транзакции."
            )

        # Округляем до 2 знаков после запятой для точной финансовой математики
        return round(float_amount, 2)


class SystemValidator:
    """
    Валидатор системных идентификаторов и параметров.
    """

    @staticmethod
    def validate_telegram_id(user_id: int) -> int:
        """
        Проверяет корректность Telegram ID пользователя.
        """
        if not isinstance(user_id, int) or user_id <= 0:
            logger.warning(f"Validation failed for Telegram ID: {user_id}")
            raise ValidationError(
                message=f"Invalid Telegram user ID: {user_id}.",
                user_message="❌ Некорректный идентификатор пользователя Telegram."
            )
        return user_id

    @staticmethod
    def validate_admin_rank(rank: int) -> int:
        """
        Проверяет, что административный ранг находится в допустимых пределах (0–12).
        """
        if not isinstance(rank, int) or rank < 0 or rank > 12:
            logger.warning(f"Validation failed for admin rank: {rank}")
            raise ValidationError(
                message=f"Invalid admin rank: {rank}. Must be between 0 and 12.",
                user_message="❌ Административный ранг должен быть в диапазоне от 0 до 12."
            )
        return rank
        