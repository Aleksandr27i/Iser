import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Загружаем локальный .env файл, если он существует
env_path = Path(__file__).resolve().parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    """
    Централизованная конфигурация проекта ISER — Real Life Simulator.
    Управляет параметрами окружения, базы данных, Telegram и игрового мира.
    """
    # Telegram Bot Settings
    BOT_TOKEN: str
    
    # Административная система (ID Главного Владельца)
    OWNER_ID: int = 8243240091
    
    # Database Settings (PostgreSQL)
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/iser_database"
    
    # Redis & Cache Settings
    USE_REDIS: bool = False
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Application Environment & Logging
    ENVIRONMENT: str = "development"  # development, staging, production
    LOG_LEVEL: str = "INFO"
    LOG_FILE_PATH: str = "logs/iser.log"
    
    # Game Settings
    GAME_TIME_SPEED_MULTIPLIER: int = 1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Глобальный экземпляр конфигурации, доступный во всех модулях проекта
config = Settings()
