"""
logging/logger.py — Фабрика логгеров и контекстные адаптеры для проекта ISER.
Предоставляет функцию get_logger() и контекстный адаптер для автоматического 
внедрения игровых идентификаторов (character_id, user_id) в логи.
"""

import logging
from typing import Optional, Dict, Any, Mapping


class IserLoggerAdapter(logging.LoggerAdapter):
    """
    Адаптер логгера для автоматического добавления контекстной информации 
    (Telegram user_id, игровой character_id) во все сообщения логирования.
    Пример вывода: [U:123456 | C:789] Персонаж успешно совершил сделку.
    """

    def process(self, msg: str, kwargs: Mapping[str, Any]) -> tuple[str, Mapping[str, Any]]:
        extra = kwargs.get("extra", {})
        merged_extra = {**self.extra, **extra}
        
        context_parts = []
        if merged_extra.get("user_id"):
            context_parts.append(f"U:{merged_extra['user_id']}")
        if merged_extra.get("character_id"):
            context_parts.append(f"C:{merged_extra['character_id']}")
            
        if context_parts:
            prefix = f"[{' | '.join(context_parts)}] "
            msg = prefix + msg
            
        return msg, kwargs


def get_logger(
    name: str,
    user_id: Optional[int] = None,
    character_id: Optional[int] = None
) -> IserLoggerAdapter:
    """
    Фабричная функция для получения настроенного логгера с поддержкой игрового контекста.
    
    :param name: Имя модуля (например, 'iser.domain.character', 'iser.economy').
    :param user_id: Telegram ID игрока (опционально).
    :param character_id: ID персонажа в базе данных (опционально).
    :return: Настроенный экземпляр IserLoggerAdapter.
    """
    base_logger = logging.getLogger(name)
    extra: Dict[str, Any] = {}
    
    if user_id is not None:
        extra["user_id"] = user_id
    if character_id is not None:
        extra["character_id"] = character_id
        
    return IserLoggerAdapter(base_logger, extra)
    