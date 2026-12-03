"""
telegram/error_handler.py — Централизованный обработчик ошибок для Aiogram 3 проекта ISER.
Перехватывает исключения на уровне диспетчера, разделяет внутреннее логирование 
и отправку игроку безопасных, понятных сообщений (user_message).
"""

import logging
from aiogram import Router
from aiogram.types import ErrorEvent, Message
from aiogram.exceptions import TelegramAPIError

from core.exceptions import IserBaseException

logger = logging.getLogger("iser.telegram.error_handler")

# Создаем выделенный роутер для обработки ошибок
error_router = Router(name="error_handler_router")


@error_router.error()
async def global_error_handler(event: ErrorEvent) -> bool:
    """
    Глобальный обработчик ошибок диспетчера Aiogram 3.
    Перехватывает все исключения, не пойманные в самих хендлерах.
    """
    exception = event.exception
    update = event.update
    
    # Пытаемся извлечь объект сообщения для отправки ответа игроку
    message: Message = None
    if update.message:
        message = update.message
    elif update.callback_query:
        message = update.callback_query.message
        try:
            await update.callback_query.answer()
        except Exception:
            pass

    # 1. Обработка бизнес-исключений проекта ISER (IserBaseException)
    if isinstance(exception, IserBaseException):
        logger.warning(
            f"Business logic exception [{exception.error_code}]: {exception.message} "
            f"(Payload: {exception.payload})"
        )
        
        user_text = exception.user_message or "⚠️ Ошибка при выполнении игрового действия."
        if message:
            try:
                await message.answer(user_text)
            except TelegramAPIError as tg_err:
                logger.error(f"Failed to send business error response to user: {tg_err}")
        return True

    # 2. Обработка непредвиденных системных ошибок (SQLAlchemy, Redis, сетевые сбои и т.д.)
    logger.error(
        f"Unhandled critical exception during Telegram update processing: {exception}",
        exc_info=exception
    )

    fallback_text = "⚠️ Внутренняя ошибка мира ISER. Администраторы уже уведомлены о сбое."
    if message:
        try:
            await message.answer(fallback_text)
        except TelegramAPIError as tg_err:
            logger.error(f"Failed to send fallback error response to user: {tg_err}")

    # Возвращаем True, чтобы подтвердить обработку ошибки и предотвратить повторный вызов
    return True
    