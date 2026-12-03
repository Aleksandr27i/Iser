"""
core/result.py — Шаблон результата операций (Operation Result Pattern) для проекта ISER.
Предоставляет функциональный подход к обработке успешных результатов и ошибок 
в сервисном слое, исключая неконтролируемые исключения и облегчая интеграцию с UI.
"""

from typing import TypeVar, Generic, Optional, Callable, Any, Dict, Union
from core.exceptions import IserBaseException

# Обобщенный тип для полезной нагрузки (данных) в результате операции
T = TypeVar("T")
E = TypeVar("E")


class OperationResult(Generic[T]):
    """
    Универсальный контейнер результата выполнения операции.
    Хранит состояние (успех/ошибка), возвращаемые данные, а также подробную 
    информацию об ошибке (код, техническое и пользовательское сообщение).
    """

    def __init__(
        self,
        success: bool,
        value: Optional[T] = None,
        error_code: Optional[str] = None,
        message: Optional[str] = None,
        user_message: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None
    ) -> None:
        self._success: bool = success
        self._value: Optional[T] = value
        self._error_code: Optional[str] = error_code
        self._message: Optional[str] = message
        self._user_message: Optional[str] = user_message
        self._payload: Optional[Dict[str, Any]] = payload or {}

    @property
    def is_success(self) -> bool:
        """Возвращает True, если операция завершилась успешно."""
        return self._success

    @property
    def is_failure(self) -> bool:
        """Возвращает True, если операция завершилась с ошибкой."""
        return not self._success

    @property
    def value(self) -> T:
        """
        Возвращает результат операции. 
        Вызывает ValueError, если операция завершилась с ошибкой.
        """
        if not self._success:
            raise ValueError(
                f"Cannot access .value on a failed OperationResult. "
                f"Error Code: {self._error_code}, Message: {self._message}"
            )
        return self._value  # type: ignore

    @property
    def error_code(self) -> Optional[str]:
        """Возвращает код ошибки (если операция неуспешна)."""
        return self._error_code

    @property
    def message(self) -> Optional[str]:
        """Возвращает техническое описание ошибки для логов."""
        return self._message

    @property
    def user_message(self) -> Optional[str]:
        """Возвращает безопасное сообщение для отображения пользователю в Telegram."""
        return self._user_message

    @property
    def payload(self) -> Dict[str, Any]:
        """Возвращает дополнительные метаданные ошибки или контекста."""
        return self._payload or {}

    # ===================================================================
    # ФАБРИЧНЫЕ МЕТОДЫ (Factory Methods)
    # ===================================================================

    @classmethod
    def ok(cls, value: Optional[T] = None) -> "OperationResult[T]":
        """
        Создает успешный результат операции с опциональными данными.
        
        :param value: Полезная нагрузка (результат).
        :return: Экземпляр OperationResult со статусом успеха.
        """
        return cls(success=True, value=value)

    @classmethod
    def fail(
        cls,
        error_code: str,
        message: str,
        user_message: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None
    ) -> "OperationResult[Any]":
        """
        Создает неуспешный результат операции с описанием ошибки.
        
        :param error_code: Уникальный строковый код ошибки (например, "INSUFFICIENT_FUNDS").
        :param message: Техническое сообщение для логирования.
        :param user_message: Текст для отправки игроку в Telegram.
        :param payload: Дополнительные параметры ошибки.
        :return: Экземпляр OperationResult со статусом ошибки.
        """
        return cls(
            success=False,
            value=None,
            error_code=error_code,
            message=message,
            user_message=user_message or "⚠️ Не удалось выполнить операцию.",
            payload=payload
        )

    @classmethod
    def from_exception(cls, exc: IserBaseException) -> "OperationResult[Any]":
        """
        Конвертирует доменное или системное исключение IserBaseException в объект OperationResult.
        """
        return cls(
            success=False,
            value=None,
            error_code=exc.error_code,
            message=exc.message,
            user_message=exc.user_message,
            payload=exc.payload
        )

    # ===================================================================
    # ВСПОМОГАТЕЛЬНЫЕ И ФУНКЦИОНАЛЬНЫЕ МЕТОДЫ (Monadic Helpers)
    # ===================================================================

    def unwrap(self) -> T:
        """
        Возвращает значение, если успех, или возбуждает исключение ValueError, если ошибка.
        """
        return self.value

    def unwrap_or(self, default_value: T) -> T:
        """
        Возвращает значение при успехе или переданное значение по умолчанию при ошибке.
        """
        if self._success:
            return self._value  # type: ignore
        return default_value

    def map(self, func: Callable[[T], Any]) -> "OperationResult[Any]":
        """
        Применяет функцию к значению результата, если операция успешна.
        Если операция неуспешна, пробрасывает ошибку дальше без изменений.
        """
        if self.is_failure:
            return self  # type: ignore
        
        try:
            new_value = func(self._value)  # type: ignore
            return OperationResult.ok(new_value)
        except Exception as e:
            return OperationResult.fail(
                error_code="MAP_OPERATION_ERROR",
                message=f"Error during OperationResult.map execution: {str(e)}",
                user_message="⚠️ Ошибка обработки данных."
            )

    def bind(self, func: Callable[[T], "OperationResult[Any]"]) -> "OperationResult[Any]":
        """
        Монадический bind (flatMap): выполняет цепочку операций, возвращающих OperationResult.
        """
        if self.is_failure:
            return self  # type: ignore
        
        try:
            return func(self._value)  # type: ignore
        except Exception as e:
            return OperationResult.fail(
                error_code="BIND_OPERATION_ERROR",
                message=f"Error during OperationResult.bind execution: {str(e)}",
                user_message="⚠️ Ошибка выполнения цепочки операций."
            )

    def __repr__(self) -> str:
        if self._success:
            return f"<OperationResult [SUCCESS] value={self._value!r}>"
        return f"<OperationResult [FAILURE] code={self._error_code!r} msg={self._message!r}>"
        