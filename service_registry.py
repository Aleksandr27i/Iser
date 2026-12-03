"""
core/service_registry.py — Реестр сервисов и контейнер зависимостей (Service Registry / DI Container) проекта ISER.
Обеспечивает централизованную регистрацию, разрешение (resolution) и управление жизненным циклом 
сервисов бизнес-логики и инфраструктуры, предотвращая циклические зависимости.
"""

import logging
from typing import Dict, Any, Callable, Type, TypeVar, Optional, cast

from core.exceptions import IserBaseException

logger = logging.getLogger("iser.core.service_registry")

T = TypeVar("T")


class ServiceRegistryError(IserBaseException):
    """Базовое исключение для ошибок реестра сервисов."""
    default_message = "Ошибка в реестре сервисов ядра."
    default_error_code = "SERVICE_REGISTRY_ERROR"


class ServiceNotFoundError(ServiceRegistryError):
    """Возникает, если запрашиваемый сервис или зависимость не зарегистрированы в контейнере."""
    default_message = "Сервис не найден в реестре зависимостей."
    default_error_code = "SERVICE_NOT_FOUND"

    def __init__(self, service_key: str, **kwargs: Any) -> None:
        super().__init__(
            message=f"Service or dependency with key '{service_key}' is not registered in CoreServiceRegistry.",
            user_message="⚠️ Внутренняя ошибка конфигурации серверных служб.",
            payload={"service_key": service_key},
            **kwargs
        )


class ServiceAlreadyRegisteredError(ServiceRegistryError):
    """Возникает при попытке повторной регистрации сервиса под тем же ключом без перезаписи."""
    default_message = "Сервис уже зарегистрирован в реестре."
    default_error_code = "SERVICE_ALREADY_REGISTERED"

    def __init__(self, service_key: str, **kwargs: Any) -> None:
        super().__init__(
            message=f"Service with key '{service_key}' is already registered in CoreServiceRegistry.",
            payload={"service_key": service_key},
            **kwargs
        )


class CoreServiceRegistry:
    """
    Центральный реестр сервисов и контейнер инверсии зависимостей (IoC Container).
    Поддерживает хранение готовых экземпляров (Singleton) и фабричных функций создания (Factory).
    """

    def __init__(self) -> None:
        # Хранилище готовых инстансов (Singletons)
        self._instances: Dict[str, Any] = {}
        
        # Хранилище фабричных функций для ленивой или динамической инициализации
        self._factories: Dict[str, Callable[["CoreServiceRegistry"], Any]] = {}
        
        logger.info("CoreServiceRegistry initialized successfully.")

    def register_instance(self, key: str, instance: Any, overwrite: bool = True) -> None:
        """
        Регистрирует готовый экземпляр объекта (Singleton) в реестре.
        
        :param key: Уникальный строковый ключ или класс сервиса.
        :param instance: Готовый объект сервиса.
        :param overwrite: Разрешить ли перезапись существующего сервиса.
        :raises ServiceAlreadyRegisteredError: Если сервис уже есть и overwrite=False.
        """
        if key in self._instances and not overwrite:
            logger.warning(f"Attempted to re-register existing service instance: '{key}' without overwrite.")
            raise ServiceAlreadyRegisteredError(service_key=key)

        self._instances[key] = instance
        logger.debug(f"Service instance successfully registered: '{key}' ({type(instance).__name__})")

    def register_factory(self, key: str, factory_func: Callable[["CoreServiceRegistry"], Any], overwrite: bool = True) -> None:
        """
        Регистрирует фабричную функцию для создания сервиса по запросу.
        
        :param key: Уникальный строковый ключ сервиса.
        :param factory_func: Функция, принимающая экземпляр реестра и возвращающая созданный объект.
        :param overwrite: Разрешить ли перезапись.
        """
        if key in self._factories and not overwrite:
            logger.warning(f"Attempted to re-register existing factory for service: '{key}' without overwrite.")
            raise ServiceAlreadyRegisteredError(service_key=key)

        self._factories[key] = factory_func
        logger.debug(f"Service factory successfully registered for key: '{key}'")

    def get(self, key: str) -> Any:
        """
        Разрешает и возвращает зарегистрированный сервис по его ключу.
        Если зарегистрирована фабрика, вызывает ее, сохраняет результат как синглтон 
        и возвращает инстанс.
        
        :param key: Строковый ключ сервиса.
        :return: Экземпляр сервиса.
        :raises ServiceNotFoundError: Если сервис не найден ни среди инстансов, ни среди фабрик.
        """
        # 1. Проверяем готовые инстансы
        if key in self._instances:
            return self._instances[key]

        # 2. Проверяем фабрики и создаем объект при наличии
        if key in self._factories:
            try:
                logger.debug(f"Instantiating service via factory for key: '{key}'")
                instance = self._factories[key](self)
                # Сохраняем созданный инстанс для последующих вызовов (синглтон)
                self._instances[key] = instance
                return instance
            except Exception as e:
                logger.error(f"Error occurred while executing factory for service '{key}': {e}", exc_info=True)
                raise ServiceRegistryError(
                    message=f"Failed to create service '{key}' via factory: {str(e)}",
                    payload={"service_key": key}
                )

        # 3. Сервис не найден
        logger.warning(f"Resolution failed: service with key '{key}' not found in CoreServiceRegistry.")
        raise ServiceNotFoundError(service_key=key)

    def resolve(self, service_type: Type[T]) -> T:
        """
        Удобный дженерик-метод разрешения зависимости по классу/типу (например, MyService).
        В качестве ключа использует полное имя класса (module.ClassName).
        
        :param service_type: Класс сервиса.
        :return: Экземпляр сервиса, приведенный к типу T.
        """
        key = f"{service_type.__module__}.{service_type.__qualname__}"
        return cast(T, self.get(key))

    def has(self, key: str) -> bool:
        """
        Проверяет, зарегистрирован ли сервис в реестре (инстанс или фабрика).
        """
        return key in self._instances or key in self._factories

    def clear(self) -> None:
        """
        Полностью очищает все зарегистрированные сервисы и фабрики (применяется при сбросе и тестах).
        """
        self._instances.clear()
        self._factories.clear()
        logger.info("CoreServiceRegistry cleared completely.")


# Глобальный синглтон реестра сервисов ядра ISER
core_service_registry = CoreServiceRegistry()
