"""
repositories/base.py — Базовый класс репозитория (BaseRepository) проекта ISER.
Предоставляет унифицированный набор асинхронных CRUD-операций 
для работы с доменными моделями через SQLAlchemy 2.0 Async Session.
"""

import logging
from typing import TypeVar, Generic, Type, Optional, Sequence, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete

from infrastructure.database.base import Base

logger = logging.getLogger("iser.repositories.base")

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """
    Универсальный базовый репозиторий (Repository Pattern).
    Инкапсулирует логику запросов к базе данных для конкретной ORM-модели,
    избавляя сервисный слой от бойлерплейт-кода SQLAlchemy.
    """

    def __init__(self, model: Type[T], session: AsyncSession) -> None:
        """
        :param model: Класс ORM-модели SQLAlchemy (например, CharacterModel, TransactionModel).
        :param session: Активная асинхронная сессия базы данных (AsyncSession).
        """
        self.model = model
        self.session = session

    async def get_by_id(self, entity_id: Any) -> Optional[T]:
        """
        Находит и возвращает сущность по ее первичному ключу (ID).
        
        :param entity_id: Первичный ключ (int, UUID, str).
        :return: Экземпляр модели или None, если запись не найдена.
        """
        logger.debug(f"Fetching {self.model.__name__} by ID: {entity_id}")
        return await self.session.get(self.model, entity_id)

    async def get_all(self, skip: int = 0, limit: int = 100) -> Sequence[T]:
        """
        Возвращает список всех сущностей с поддержкой пагинации (смещение и лимит).
        
        :param skip: Количество пропускаемых записей (offset).
        :param limit: Максимальное количество возвращаемых записей.
        :return: Последовательность экземпляров модели.
        """
        logger.debug(f"Fetching all {self.model.__name__} records (skip={skip}, limit={limit})")
        stmt = select(self.model).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def add(self, entity: T) -> T:
        """
        Добавляет новую сущность в сессию базы данных и фиксирует изменения (flush).
        
        :param entity: Экземпляр ORM-модели.
        :return: Сохраненный экземпляр сущности (с заполненными авто-полями).
        """
        logger.debug(f"Adding new {self.model.__name__} entity to session.")
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def add_all(self, entities: Sequence[T]) -> Sequence[T]:
        """
        Массовое добавление списка сущностей в базу данных.
        
        :param entities: Список экземпляров ORM-модели.
        :return: Список добавленных сущностей.
        """
        logger.debug(f"Adding batch of {len(entities)} {self.model.__name__} entities.")
        self.session.add_all(entities)
        await self.session.flush()
        for entity in entities:
            await self.session.refresh(entity)
        return entities

    async def update(self, entity: T) -> T:
        """
        Обновляет сущность в базе данных.
        
        :param entity: Измененный экземпляр ORM-модели.
        :return: Обновленный экземпляр сущности.
        """
        logger.debug(f"Updating {self.model.__name__} entity.")
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def delete(self, entity: T) -> bool:
        """
        Удаляет переданную сущность из базы данных.
        
        :param entity: Экземпляр ORM-модели для удаления.
        :return: True в случае успеха.
        """
        logger.debug(f"Deleting {self.model.__name__} entity.")
        await self.session.delete(entity)
        await self.session.flush()
        return True

    async def delete_by_id(self, entity_id: Any) -> bool:
        """
        Удаляет сущность по ее первичному ключу.
        
        :param entity_id: Идентификатор удаляемой записи.
        :return: True, если запись была найдена и удалена, иначе False.
        """
        logger.debug(f"Deleting {self.model.__name__} entity by ID: {entity_id}")
        entity = await self.get_by_id(entity_id)
        if entity:
            await self.session.delete(entity)
            await self.session.flush()
            return True
        return False

    async def count(self) -> int:
        """
        Возвращает общее количество записей данной модели в таблице.
        """
        stmt = select(func.count()).select_from(self.model)
        result = await self.session.execute(stmt)
        count_val = result.scalar_one_or_none()
        return count_val if count_val is not None else 0
        