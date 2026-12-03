# 📦 Спецификация модулей проекта ISER (Telegram MMORPG)

Документ описывает декомпозицию проекта на изолированные модули, их зоны ответственности, интерфейсы взаимодействия и внутреннюю структуру в рамках Чистой архитектуры (Clean Architecture).

---

## 1. Схема взаимодействия модулей (Dependency Flow)

```text
[ Presentation (Telegram Bot / FastAPI) ]
                   │
                   ▼
       [ Application (Use Cases) ]
                   │
                   ▼
         [ Domain (Core Business) ]  <--- (Чистое ядро, без внешних зависимостей)
                   ▲
                   │
    [ Infrastructure (DB, Redis, Security) ]
    