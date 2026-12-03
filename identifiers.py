"""
core/identifiers.py — Модуль генерации уникальных идентификаторов и токенов проекта ISER.
Обеспечивает генерацию UUIDv4, безопасных криптографических токенов, 
банковских счетов (IBAN), номеров документов и уникальных ID предметов.
"""

import uuid
import secrets
import string
import logging
from typing import Final

logger = logging.getLogger("iser.core.identifiers")


class IDGenerator:
    """
    Централизованный сервис генерации идентификаторов и безопасных токенов.
    Используется во всех слоях системы (Core, Domain, Application, Infrastructure).
    """

    # Наборы символов для генерации строковых токенов и промокодов
    ALPHA_NUMERIC: Final[str] = string.ascii_letters + string.digits
    NUMERIC_ONLY: Final[str] = string.digits
    UPPER_ALPHA_NUMERIC: Final[str] = string.ascii_uppercase + string.digits

    @staticmethod
    def generate_uuid() -> str:
        """
        Генерирует стандартный строковый UUID v4.
        
        :return: Строка вида 'f47ac10b-58cc-4372-a567-0e02b2c3d479'.
        """
        return str(uuid.uuid4())

    @staticmethod
    def generate_short_uuid() -> str:
        """
        Генерирует компактный 8-символьный идентификатор на основе UUID v4.
        Удобно для коротких ссылок, логов и быстрых ссылок Telegram.
        """
        return uuid.uuid4().hex[:8].upper()

    @staticmethod
    def generate_token(length: int = 32) -> str:
        """
        Генерирует криптографически стойкий случайный токен заданной длины.
        Подходит для сброса паролей, сессионных ключей и авторизационных токенов.
        
        :param length: Длина генерируемого токена (по умолчанию 32).
        :return: Случайная безопасная строка.
        """
        return secrets.token_urlsafe(length)[:length]

    @staticmethod
    def generate_bank_account_number(country_code: str = "IS") -> str:
        """
        Генерирует форматный номер банковского счета (в стиле IBAN) для игрока.
        Формат: ISER-XXXX-XXXX-XXXX-XXXX
        
        :param country_code: Префикс страны/банка в игре (по умолчанию 'IS' — ISER Bank).
        :return: Уникальный банковский номер счета.
        """
        part1 = "".join(secrets.choice(IDGenerator.NUMERIC_ONLY) for _ in range(4))
        part2 = "".join(secrets.choice(IDGenerator.NUMERIC_ONLY) for _ in range(4))
        part3 = "".join(secrets.choice(IDGenerator.NUMERIC_ONLY) for _ in range(4))
        part4 = "".join(secrets.choice(IDGenerator.NUMERIC_ONLY) for _ in range(4))
        
        account_number = f"{country_code}{part1}-{part2}-{part3}-{part4}"
        return account_number

    @staticmethod
    def generate_item_instance_id() -> str:
        """
        Генерирует уникальный идентификатор для конкретного экземпляра предмета инвентаря.
        Формат: ITM_<HEX_TIMESTAMP>_<UUID_SHORT>
        """
        short_id = uuid.uuid4().hex[:6].upper()
        return f"ITM_{short_id}"

    @staticmethod
    def generate_transaction_reference() -> str:
        """
        Генерирует уникальный референс финансовой транзакции.
        Формат: TX_<TIMESTAMP_HEX>_<SEC_RANDOM>
        """
        token = secrets.token_hex(4).upper()
        return f"TX_{token}"

    @staticmethod
    def generate_promo_code(prefix: str = "ISER", length: int = 8) -> str:
        """
        Генерирует читаемый промокод или подарочный код.
        Формат: ISER-XXXXXX
        
        :param prefix: Префикс промокода.
        :param length: Длина случайной части.
        """
        random_part = "".join(secrets.choice(IDGenerator.UPPER_ALPHA_NUMERIC) for _ in range(length))
        return f"{prefix}-{random_part}"
        