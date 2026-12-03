"""
telegram/webhook.py — FastAPI сервер для обработки вебхуков Telegram-бота проекта ISER.
Обеспечивает безопасный прием апдейтов, проверку секретных токенов, 
управление жизненным циклом вебхука и интеграцию с инфраструктурой.
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict, Any, Optional

from fastapi import FastAPI, Request, HTTPException, status, Header
from aiogram import Bot, Dispatcher
from aiogram.types import Update

from telegram.bot_factory import BotFactory
from infrastructure.database.connection import db_manager
from infrastructure.database.health import DatabaseHealthChecker
from cache import cache_manager
from core.exceptions import IserBaseException

logger = logging.getLogger("iser.telegram.webhook")


class WebhookServerConfig:
    """Конфигурация параметров вебхук-сервера."""
    webhook_path: str = os.getenv("WEBHOOK_PATH", "/webhook")
    webhook_host: str = os.getenv("WEBHOOK_HOST", "0.0.0.0")
    webhook_port: int = int(os.getenv("WEBHOOK_PORT", "8000"))
    public_url: str = os.getenv("WEBHOOK_PUBLIC_URL", "https://yourdomain.com")
    secret_token: str = os.getenv("WEBHOOK_SECRET_TOKEN", "iser_secure_webhook_secret_key_2026")


def create_webhook_app() -> FastAPI:
    """
    Фабрика создания и настройки FastAPI приложения для обработки вебхуков Telegram.
    
    :return: Настроенный экземпляр FastAPI.
    """
    logger.info("Initializing FastAPI application for Telegram Webhooks...")

    # Создаем глобальные экземпляры Bot и Dispatcher
    bot, dp = BotFactory.create_application()
    config = WebhookServerConfig()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Управление жизненным циклом приложения (Lifespan): Startup & Shutdown."""
        logger.info("FastAPI lifespan startup: initializing infrastructure...")
        try:
            # 1. Инициализируем базу данных и кэш
            if not await db_manager.ping():
                await db_manager.init()
            if not await cache_manager.ping():
                await cache_manager.connect()

            # 2. Устанавливаем вебхук в Telegram
            webhook_full_url = f"{config.public_url.rstrip('/')}{config.webhook_path}"
            logger.info(f"Setting Telegram webhook URL: {webhook_full_url}")
            
            await bot.set_webhook(
                url=webhook_full_url,
                secret_token=config.secret_token,
                drop_pending_updates=True,
                allowed_updates=dp.resolve_used_update_types()
            )
            
            bot_info = await bot.get_me()
            logger.info(f"Webhook successfully configured for @{bot_info.username}. Server is ready.")
        except Exception as e:
            logger.error(f"Failed to start webhook server infrastructure: {e}", exc_info=True)
            raise

        yield

        logger.info("FastAPI lifespan shutdown: releasing resources...")
        try:
            # Удаляем вебхук и закрываем соединения
            logger.info("Removing Telegram webhook...")
            await bot.delete_webhook()
            
            await cache_manager.close()
            await db_manager.close()
            await bot.session.close()
            logger.info("Webhook server shut down gracefully.")
        except Exception as e:
            logger.error(f"Error during webhook server shutdown: {e}", exc_info=True)

    app = FastAPI(
        title="ISER MMORPG Telegram Bot Webhook Server",
        version="1.0.0",
        lifespan=lifespan
    )

    # Сохраняем ссылки в стейте приложения для доступа из эндпоинтов
    app.state.bot = bot
    app.state.dp = dp
    app.state.config = config

    @app.post(config.webhook_path)
    async def telegram_webhook_endpoint(
        request: Request,
        x_telegram_bot_api_secret_token: Optional[str] = Header(None)
    ) -> Dict[str, Any]:
        """
        Основной эндпоинт для приема входящих апдейтов от Telegram.
        Проверяет секретный токен и передает апдейт в диспетчер Aiogram 3.
        """
        # Безопасность: проверяем секретный токен Telegram
        if x_telegram_bot_api_secret_token != config.secret_token:
            logger.warning(
                f"Unauthorized webhook access attempt with invalid secret token: '{x_telegram_bot_api_secret_token}'"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid secret token"
            )

        try:
            data = await request.json()
            update = Update.model_validate(data, context={"bot": bot})
            
            # Передаем апдейт в диспетчер
            await dp.feed_update(bot=bot, update=update)
            return {"status": "ok"}
        except Exception as e:
            logger.error(f"Error processing incoming Telegram update: {e}", exc_info=True)
            # Возвращаем 200 OK даже при ошибке обработки в боте, 
            # чтобы Telegram не устраивал бесконечный ретри (retry storm)
            return {"status": "error", "message": str(e)}

    @app.get("/health", status_status=status.HTTP_200_OK if True else 200)
    async def health_check() -> Dict[str, Any]:
        """
        Эндпоинт проверки здоровья (Health Check) для мониторинга и Docker/Kubernetes.
        Проверяет доступность базы данных и кэша Redis.
        """
        db_report = await DatabaseHealthChecker.check_health()
        redis_ok = await cache_manager.ping()

        is_overall_healthy = db_report.is_healthy and redis_ok
        status_code = status.HTTP_200_OK if is_overall_healthy else status.HTTP_503_SERVICE_UNAVAILABLE

        return {
            "status": "healthy" if is_overall_healthy else "unhealthy",
            "database": db_report.to_dict(),
            "redis": {"is_connected": redis_ok}
        }

    return app


# Экземпляр приложения для запуска через ASGI-сервер (например, Uvicorn)
# Команда запуска: uvicorn telegram.webhook:app --factory --host 0.0.0.0 --port 8000
app = create_webhook_app()
