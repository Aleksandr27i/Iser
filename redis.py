"""
infrastructure/cache/redis.py — Расширенные инструменты Redis для проекта ISER.
Реализует распределенные блокировки (Distributed Locks) для защиты от гонок данных 
при финансовых транзакциях и бот-антиспам (Rate Limiting).
"""

import logging
import asyncio
import uuid
from typing import Optional, AsyncContextManager
from contextlib import asynccontextmanager

from cache import cache_manager, CacheError

logger = logging.getLogger("iser.infrastructure.cache.redis")


class RedisDistributedLock:
    """
    Распределенная блокировка на базе Redis (Distributed Lock).
    Используется для атомарного выполнения критических секций (например, перевод денег,
    покупка недвижимости, бои), предотвращая параллельное изменение данных одним персонажем.
    """

    def __init__(self, lock_key: str, expire_seconds: int = 10, timeout_seconds: float = 5.0) -> None:
        self.lock_key = f"lock:{lock_key}"
        self.expire_seconds = expire_seconds
        self.timeout_seconds = timeout_seconds
        self.identifier = str(uuid.uuid4())
        self._acquired = False

    async def acquire(self) -> bool:
        """Пытается захватить блокировку с таймаутом."""
        start_time = asyncio.get_running_loop().time()
        client = cache_manager.client

        while asyncio.get_running_loop().time() - start_time < self.timeout_seconds:
            try:
                # Устанавливаем ключ только если он отсутствует (NX) с временем жизни (EX)
                acquired = await client.set(
                    self.lock_key,
                    self.identifier,
                    ex=self.expire_seconds,
                    nx=True
                )
                if acquired:
                    self._acquired = True
                    logger.debug(f"Distributed lock acquired for key: '{self.lock_key}' (ID: {self.identifier})")
                    return True
            except Exception as e:
                logger.error(f"Error acquiring Redis lock '{self.lock_key}': {e}", exc_info=True)

            # Ждем перед повторной попыткой (spin-lock с паузой)
            await asyncio.sleep(0.05)

        logger.warning(f"Timeout reached while trying to acquire Redis lock for key: '{self.lock_key}'")
        return False

    async def release(self) -> None:
        """Освобождает блокировку, гарантируя удаление только своего токена (Lua-скрипт или проверка)."""
        if not self._acquired:
            return

        try:
            client = cache_manager.client
            # Безопасное удаление: удаляем ключ только если его значение совпадает с нашим идентификатором
            lua_script = """
                if redis.call("get", KEYS[1]) == ARGV[1] then
                    return redis.call("del", KEYS[1])
                else
                    return 0
                end
            """
            await client.eval(lua_script, 1, self.lock_key, self.identifier)
            self._acquired = False
            logger.debug(f"Distributed lock released for key: '{self.lock_key}'")
        except Exception as e:
            logger.error(f"Error releasing Redis lock '{self.lock_key}': {e}", exc_info=True)


@asynccontextmanager
async def acquire_lock(lock_key: str, expire_seconds: int = 10, timeout_seconds: float = 5.0) -> AsyncContextManager[bool]:
    """
    Асинхронный контекстный менеджер для удобного использования распределенных блокировок.
    
    Пример использования:
        async with acquire_lock(f"character:{character_id}:action"):
            # критическая секция кода
    """
    lock = RedisDistributedLock(lock_key, expire_seconds, timeout_seconds)
    acquired = await lock.acquire()
    if not acquired:
        raise CacheError(
            message=f"Could not acquire lock for resource '{lock_key}'",
            user_message="⏳ Персонаж занят другим действием. Попробуйте через секунду."
        )
    try:
        yield acquired
    finally:
        await lock.release()


class RedisRateLimiter:
    """
    Ограничитель частоты запросов (Rate Limiter) на базе Redis.
    Защищает Telegram-бота от спама командами и злоупотребления быстрыми кликами.
    """

    @staticmethod
    async def check_rate_limit(user_id: int, action_key: str, limit: int, period_seconds: int) -> bool:
        """
        Проверяет, не превысил ли пользователь лимит действий за указанный период.
        
        :param user_id: Telegram ID пользователя.
        :param action_key: Ключ действия (например, 'crime', 'casino', 'message').
        :param limit: Максимальное количество разрешенных действий.
        :param period_seconds: Период времени в секундах.
        :return: True, если лимит в норме, False — если превышен (спам).
        """
        key = f"ratelimit:{user_id}:{action_key}"
        try:
            client = cache_manager.client
            current = await client.get(key)
            
            if current is None:
                # Первое действие за период
                await client.set(key, 1, ex=period_seconds)
                return True

            count = int(current)
            if count >= limit:
                logger.warning(f"Rate limit exceeded for user {user_id} on action '{action_key}'")
                return False

            # Инкрементируем счетчик
            await client.incr(key)
            return True
        except Exception as e:
            logger.error(f"Rate limiter error for user {user_id}: {e}", exc_info=True)
            # В случае сбоя Redis разрешаем действие, чтобы не блокировать игрока
            return True
            