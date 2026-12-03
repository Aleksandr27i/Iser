"""
migrations/env.py — Конфигурационный файл окружения миграций Alembic для ISER.

Настроен для работы с асинхронным SQLAlchemy 2.0 и драйвером asyncpg.
Обеспечивает синхронизацию схемы метаданных (Base.metadata) с базой данных PostgreSQL
при выполнении команд alembic (revision, upgrade, downgrade).
"""

import asyncio
from logging.config import fileConfig
import os
import sys

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Добавляем корневую директорию проекта в sys.path, чтобы Alembic мог свободно импортировать пакет iser
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Импортируем базовый класс Base и все ORM-модели из пакета базы данных ISER.
# Это гарантирует, что Alembic увидит все таблицы (User, Character, LedgerEntry и др.)
# при вызове команды `alembic revision --autogenerate`.
from iser.database import Base
from iser.database.models.user_model import UserModel
from iser.database.models.character_model import CharacterModel
from iser.database.models.ledger_model import LedgerEntryModel

# Получаем объект конфигурации Alembic, который предоставляет доступ к значениям из alembic.ini
config = context.config

# Интерпретируем файл конфигурации Alembic для логирования Python.
# Эта строка настраивает логгеры в соответствии с секциями в alembic.ini.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Указываем целевой объект метаданных для поддержки автогенерации миграций (--autogenerate)
target_metadata = Base.metadata


def get_database_url() -> str:
    """
    Динамически получает строку подключения к базе данных PostgreSQL.
    Приоритет отдается переменной окружения DATABASE_URL, что критично для контейнеризации (Docker)
    и CI/CD пайплайнов. Если переменная не задана, используется значение из alembic.ini.
    """
    env_database_url = os.getenv("DATABASE_URL")
    if env_database_url:
        # Убеждаемся, что строка подключения использует асинхронный драйвер asyncpg
        if env_database_url.startswith("postgresql://"):
            return env_database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return env_database_url
    
    # Fallback на значение из конфигурационного файла alembic.ini
    ini_url = config.get_main_option("sqlalchemy.url")
    if ini_url and ini_url.startswith("postgresql://"):
        return ini_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return ini_url


def run_migrations_offline() -> None:
    """
    Запуск миграций в «оффлайн» режиме (Offline Mode).
    
    В этом режиме Alembic генерирует чистые SQL-скрипты миграций без реального подключения к базе данных PostgreSQL.
    Используется команда: alembic upgrade head --sql
    """
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,          # Проверять изменения типов колонок при автогенерации
        compare_server_default=True, # Проверять изменения дефолтных значений на уровне БД
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """
    Вспомогательная функция для запуска миграций через активное соединение с базой данных.
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Асинхронный запуск миграций в «онлайн» режиме (Online Mode) с использованием async_engine_from_config.
    Создает асинхронный движок SQLAlchemy и выполняет миграции напрямую в подключенной базе данных PostgreSQL.
    """
    # Создаем конфигурационный словарь на основе alembic.ini, подменяя URL на динамический
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_database_url()

    # Создаем асинхронный движок базы данных
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool, # Для миграций пул соединений не нужен
    )

    async with connectable.connect() as connection:
        # Запускаем синхронный контекст миграций в асинхронном потоке выполнения через run_sync
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """
    Точка входа для запуска миграций в «онлайн» режиме.
    Вызывает асинхронную функцию управления миграциями через asyncio.run.
    """
    asyncio.run(run_async_migrations())


# Определяем режим запуска Alembic (оффлайн или онлайн)
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
    