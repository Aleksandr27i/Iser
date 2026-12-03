"""
cache/keys.py — Централизованный реестр ключей кэша Redis проекта ISER.
Предоставляет стандартизированную фабрику ключей для всех доменов игры,
предотвращая коллизии, опечатки и использование магических строк.
"""

from typing import Union


class CacheKeys:
    """
    Фабрика генерации ключей кэша Redis, структурированная по доменам проекта ISER.
    """

    # =========================================================================
    # 1. ДОМЕН ПЕРСОНАЖЕЙ (Character Domain)
    # =========================================================================

    @staticmethod
    def character_profile(character_id: Union[str, int]) -> str:
        """Кэш основного профиля персонажа (возраст, здоровье, путь, статус)."""
        return f"character:profile:{character_id}"

    @staticmethod
    def character_inventory(character_id: Union[str, int]) -> str:
        """Кэш инвентаря и экипировки персонажа."""
        return f"character:inventory:{character_id}"

    @staticmethod
    def character_life_path(character_id: Union[str, int]) -> str:
        """Кэш текущего жизненного пути, болезней и криминального статуса."""
        return f"character:lifepath:{character_id}"

    # =========================================================================
    # 2. РАСПРЕДЕЛЕННЫЕ БЛОКИРОВКИ (Distributed Locks)
    # =========================================================================

    @staticmethod
    def lock_character(character_id: Union[str, int]) -> str:
        """Ключ блокировки для предотвращения гонок данных при действиях персонажа."""
        return f"lock:character:{character_id}"

    @staticmethod
    def lock_transaction(reference: str) -> str:
        """Ключ блокировки для финансовых транзакций."""
        return f"lock:transaction:{reference}"

    # =========================================================================
    # 3. ЭКОНОМИКА И БАНКИ (Economy & Finance Domain)
    # =========================================================================

    @staticmethod
    def character_balance(character_id: Union[str, int]) -> str:
        """Кэш баланса кошелька персонажа (Iser Coin)."""
        return f"economy:balance:{character_id}"

    @staticmethod
    def bank_account(account_number: str) -> str:
        """Кэш данных банковского счета (IBAN)."""
        return f"economy:bank:{account_number}"

    # =========================================================================
    # 4. АНТИСПАМ И ЛИМИТЫ (Rate Limiting)
    # =========================================================================

    @staticmethod
    def rate_limit(user_id: int, action_key: str) -> str:
        """Ключ счетчика запросов для защиты от спама (Rate Limiter)."""
        return f"ratelimit:{user_id}:{action_key}"

    # =========================================================================
    # 5. СИСТЕМНЫЕ ДАННЫЕ И ДВИЖОК (System / Engine)
    # =========================================================================

    @staticmethod
    def game_time() -> str:
        """Ключ кэша текущего игрового времени и года (1 неделя = 1 год)."""
        return "system:game_time"

    @staticmethod
    def feature_flags() -> str:
        """Кэш состояния флажков функций (Feature Flags)."""
        return "system:feature_flags"
        