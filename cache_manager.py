"""
cache/manager.py — Продвинутый менеджер кэша и Redis-клиент для проекта ISER.
Обеспечивает типизированное кэширование, префиксы ключей (namespaces), 
автоматическую сериализацию в JSON и пакетные операции.
"""

import os
import json
import logging
from typing import Any, Optional, Union, List, Dict
import redis.asyncio as aioredis
from redis.asyncio.client import Redis

from core.exceptions import IserBaseException

logger = logging.getLogger("iser.cache.manager")


class CacheError(IserBaseException):
    """Базовое исключение для ошибок кэша и Redis."""
    default_message = "Ошибка работы с кэшем Redis."
    default_error_code = "CACHE_ERROR"


class CacheManager:
    """
    Менеджер кэша с поддержкой пространств имен (namespaces), автоматической 
    сериализации, TTL и пакетных операций.
    """

    def __init__(
        self,
        redis_url: Optional[str] = None,
        default_ttl: Optional[int] = None,
        prefix: str = "iser"
    ) -> None:
        self._redis_url: str = redis_url or os.getenv(
            "REDIS_URL",
            "redis://localhost:6379/0"
        )
        self._default_ttl: Optional[int] = default_ttl
        self._prefix: str = prefix
        self._client: Optional[Redis] = None

    async def connect(self, redis_url: Optional[str] = None) -> None:
        """
        Инициализирует подключение к Redis и пул асинхронных соединений.
        
        :param redis_url: Строка подключения к Redis.
        """
        if redis_url:
            self._redis_url = redis_url

        logger.info("Connecting to Redis cache backend...")
        try:
            self._client = aioredis.from_url(
                self._redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5.0,
                socket_keepalive=True,
            )
            await self._client.ping()
            logger.info("Redis cache backend connected successfully.")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}", exc_info=True)
            raise CacheError(
                message=f"Could not connect to Redis: {str(e)}",
                payload={"redis_url": self._redis_url}
            )

    async def close(self) -> None:
        """
        Корректно закрывает соединения с Redis.
        """
        if self._client is not None:
            logger.info("Closing Redis cache connections...")
            await self._client.close()
            self._client = None
            logger.info("Redis cache connections closed.")

    @property
    def client(self) -> Redis:
        """Возвращает активный клиент Redis."""
        if self._client is None:
            raise CacheError(
                message="CacheManager is not initialized. Call connect() first.",
                payload={"status": "uninitialized"}
            )
        return self._client

    def _make_key(self, key: str) -> str:
        """
        Формирует полный ключ с учетом глобального префикса проекта (пространства имен).
        Пример: 'character:123' -> 'iser:character:123'
        """
        if key.startswith(f"{self._prefix}:"):
            return key
        return f"{self._prefix}:{key}"

    async def get(self, key: str) -> Optional[Any]:
        """
        Получает и автоматически десериализует значение из кэша.
        
        :param key: Ключ кэша.
        :return: Распарсенный объект (dict, list, str, int) или None.
        """
        full_key = self._make_key(key)
        try:
            val = await self.client.get(full_key)
            if val is None:
                return None
            try:
                return json.loads(val)
            except (json.JSONDecodeError, TypeError):
                return val
        except Exception as e:
            logger.error(f"Cache GET error for key '{full_key}': {e}", exc_info=True)
            return None

    async def set(
        self,
        key: str,
        value: Any,
        expire_seconds: Optional[int] = None
    ) -> bool:
        """
        Сохраняет значение в кэш с автоматической сериализацией в JSON.
        
        :param key: Ключ кэша.
        :param value: Данные для сохранения.
        :param expire_seconds: Время жизни ключа в секундах (TTL).
        :return: True в случае успеха.
        """
        full_key = self._make_key(key)
        ttl = expire_seconds if expire_seconds is not None else self._default_ttl
        try:
            if not isinstance(value, (str, int, float, bytes)):
                serialized = json.dumps(value, ensure_ascii=False)
            else:
                serialized = value

            await self.client.set(full_key, serialized, ex=ttl)
            return True
        except Exception as e:
            logger.error(f"Cache SET error for key '{full_key}': {e}", exc_info=True)
            return False

    async def delete(self, key: str) -> bool:
        """
        Удаляет ключ из кэша.
        """
        full_key = self._make_key(key)
        try:
            result = await self.client.delete(full_key)
            return result > 0
        except Exception as e:
            logger.error(f"Cache DELETE error for key '{full_key}': {e}", exc_info=True)
            return False

    async def exists(self, key: str) -> bool:
        """
        Проверяет существование ключа в кэше.
        """
        full_key = self._make_key(key)
        try:
            result = await self.client.exists(full_key)
            return result > 0
        except Exception as e:
            logger.error(f"Cache EXISTS error for key '{full_key}': {e}", exc_info=True)
            return False

    async def clear_pattern(self, pattern: str) -> int:
        """
        Удаляет все ключи, соответствующие заданному паттерну (например, 'character:*').
        Использует безопасный неблокирующий курсор SCAN вместо KEYS.
        
        :param pattern: Шаблон ключей для очистки.
        :return: Количество удаленных ключей.
        """
        full_pattern = self._make_key(pattern)
        try:
            cursor = 0
            deleted_count = 0
            while True:
                cursor, keys = await self.client.scan(cursor, match=full_pattern, count=100)
                if keys:
                    deleted_count += await self.client.delete(*keys)
                if cursor == 0:
                    break
            logger.info(f"Cleared {deleted_count} cache keys matching pattern '{full_pattern}'")
            return deleted_count
        except Exception as e:
            logger.error(f"Cache clear_pattern error for '{full_pattern}': {e}", exc_info=True)
            return 0

    async def ping(self) -> bool:
        """
        Проверяет доступность сервера Redis.
        """
        if self._client is None:
            return False
        try:
            return await self._client.ping()
        except Exception as e:
            logger.error(f"Cache ping health check failed: {e}")
            return False


# Глобальный синглтон менеджера кэша ISER
cache_manager = CacheManager()
