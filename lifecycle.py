import logging
from aiogram import Bot, Dispatcher
from app.bootstrap import AppContainer

logger = logging.getLogger("iser.lifecycle")


async def run_application_lifecycle(container: AppContainer) -> None:
    """
    Запускает жизненный цикл приложения: обработку входящих запросов Telegram 
    и фоновые процессы.
    """
    bot: Bot = container.bot
    dp: Dispatcher = container.dispatcher

    try:
        # Получаем информацию о боте для проверки токена
        bot_info = await bot.get_me()
        logger.info(f"Bot started successfully: @{bot_info.username} (ID: {bot_info.id})")

        # Удаляем вебхуки на случай зависших обновлений и запускаем поллинг
        # (В production режиме здесь может быть настройка Webhook)
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Starting Telegram polling loop...")
        
        await dp.start_polling(bot)

    except Exception as e:
        logger.error(f"Error during application lifecycle execution: {e}", exc_info=True)
        raise
    finally:
        logger.info("Stopping application lifecycle...")


async def shutdown_application(container: AppContainer) -> None:
    """
    Безопасное завершение работы всех компонентов приложения (Graceful Shutdown).
    """
    logger.info("Executing graceful shutdown procedures...")

    # 1. Закрытие сессии бота
    if container.bot:
        await container.bot.session.close()
        logger.info("Telegram bot session closed.")

    # 2. Закрытие пула соединений с базой данных
    if container.db_engine:
        await container.db_engine.dispose()
        logger.info("Database engine connections disposed.")

    logger.info("All systems shut down safely.")
    