# 🏛️ Архитектурная спецификация проекта ISER (Telegram MMORPG)

Документ описывает высокоуровневую и детальную архитектуру масштабной многопользовательской ролевой онлайн-игры (MMORPG) в Telegram **ISER**, спроектированной с применением принципов **Чистой архитектуры (Clean Architecture)** и **Domain-Driven Design (DDD)**.

---

## 1. Ключевые архитектурные принципы

1. **Строгое разделение ответственности (Separation of Concerns)**:
   - Бизнес-логика (Domain) изолирована от внешних фреймворков, базы данных и интерфейсов ввода-вывода (Telegram, WebApp, FastAPI).
2. **Правило зависимостей (Dependency Rule)**:
   - Зависимости направлены исключительно внутрь: от внешних слоев (Presentation, Infrastructure) к ядру (Domain). Доменный слой ничего не знает о SQLAlchemy, Aiogram или Redis.
3. **Атомарность и транзакционность**:
   - Изменения игрового мира (экономика, пермадет, инвентарь) выполняются через паттерн Unit of Work с гарантией консистентности данных в PostgreSQL.
4. **Отказоустойчивость и безопасность**:
   - Многоуровневая защита (HMAC initData, RBAC, Rate Limiting, Anti-Fraud, шифрование секретов Fernet) и централизованный мониторинг (Prometheus, Sentry, Audit Trail).

---

## 2. Технологический стек

| Компонент | Технология / Библиотека | Назначение |
| :--- | :--- | :--- |
| **Язык программирования** | Python 3.12+ | Асинхронное ядро, строгая типизация (`typing`, `Pydantic v2`) |
| **Telegram Framework** | Aiogram 3.x | Асинхронный фреймворк для Telegram Bot API (FSM, Handlers, Middlewares) |
| **База данных** | PostgreSQL 16+ | Основное реляционное хранилище игровых данных |
| **ORM & Драйвер** | SQLAlchemy 2.0 (Async) + `asyncpg` | Асинхронное управление моделями, миграции (Alembic) |
| **Кэш и Блокировки** | Redis 7+ | Хранение сессий, rate limiting, распределенные блокировки (`Redlock`) |
| **Фоновые задачи** | APScheduler | Обработка игрового времени, старения, налогов и зарплат |
| **Метрики и Телеметрия**| Prometheus (`prometheus_client`) | Экспорт системных метрик производительности и задержек |
| **Безопасность** | `cryptography` (Fernet) + HMAC | Шифрование конфиденциальных данных и верификация initData |
| **Тестирование** | `pytest` + `pytest-asyncio` | Модульное и интеграционное тестирование в памяти (`aiosqlite`) |

---

## 3. Структура каталогов проекта (Directory Structure)

```text
iser/
├── domain/                         # 🧠 Доменный слой (Core DDD)
│   ├── entities/                   # Сущности и агрегаты (Character, Item, Faction)
│   ├── value_objects/              # Объекты-значения (Money, Coordinates, Skills)
│   ├── services/                   # Чистые доменные сервисы (расчеты боя, болезней, старения)
│   └── exceptions.py               # Доменные бизнес-исключения
├── application/                    # ⚙️ Слой сценариев использования (Use Cases)
│   ├── use_cases/                  # Бизнес-сценарии (CreateCharacter, TransferMoney, SettleTax)
│   └── interfaces/                 # Абстрактные интерфейсы репозиториев (Ports)
├── infrastructure/                 # 🔌 Инфраструктурный слой (Adapters)
│   ├── database/                   # SQLAlchemy ORM модели, миграции, пулы
│   │   └── models/                 # CharacterModel, UserModel, EconomyModel и др.
│   ├── repositories/               # Реализации репозиториев (CharacterRepository)
│   ├── cache/                      # Redis менеджер и клиенты кэширования
│   ├── scheduler/                  # Фоновые задачи APScheduler
│   └── security/                   # Подсистемы безопасности:
│       ├── authentication.py       # HMAC initData верификация Telegram
│       ├── authorization.py        # RBAC ролевая модель и фильтры
│       ├── rate_limit.py           # Антиспам-мидлварь Redis
│       ├── anti_fraud.py           # Защита от экономических эксплойтов
│       ├── input_security.py       # Санитаризация и HTML-экранирование
│       └── secrets.py              # Конфигурация и симметричное шифрование Fernet
├── presentation/                   # 📱 Презентационный слой (Telegram Bot UI)
│   ├── handlers/                   # Хендлеры сообщений и callback-квериев
│   ├── keyboards/                  # Inline и Reply клавиатуры
│   ├── formatters/                 # Форматирование текстов и игровых вьюх
│   └── states/                     # FSM состояния диалогов Aiogram
├── monitoring/                     # 📊 Мониторинг и наблюдаемость
│   ├── metrics.py                  # Prometheus метрики
│   ├── healthcheck.py              # Liveness / Readiness пробы
│   ├── performance.py              # Профилирование медленных запросов
│   ├── alerts.py                   # Система критических алертов
│   └── error_tracking.py           # Трекинг ошибок и интеграция с Sentry
├── logging/                        # 📝 Логирование и аудит
│   ├── formatters.py               # JSON и цветные консольные форматтеры
│   └── audit.py                    # Неизменяемый журнал аудита безопасности (Audit Trail)
├── tests/                          # 🧪 Тесты
│   ├── conftest.py                 # Фикстуры pytest и БД в памяти
│   ├── unit/                       # Модульные тесты домена
│   └── integration/                # Интеграционные тесты репозиториев
└── main.py                         # Точка входа приложения
