"""
domain/enums/roles.py — Перечисление ролей и административных рангов в ISER.
Определяет иерархию доступа пользователей и прав управления (от Игрока до Владельца).
"""

from enum import IntEnum


class AdminRank(IntEnum):
    """
    13-уровневая иерархия административных и игровых рангов (от 0 до 12).
    Использует IntEnum для удобного сравнения уровней доступа (например, rank >= AdminRank.MODERATOR).
    """
    PLAYER = 0          # Игрок / Гражданин
    NEW_HELPER = 1      # Стажер / Младший помощник
    HELPER = 2          # Помощник по игре
    SENIOR_HELPER = 3   # Старший помощник
    MODERATOR = 4       # Младший модератор
    SENIOR_MODERATOR = 5# Старший модератор
    ADMINISTRATOR = 6   # Администратор
    SENIOR_ADMIN = 7    # Старший администратор
    CHIEF_ADMIN = 8     # Главный администратор
    CURATOR = 9         # Куратор проекта / направления
    SPECIAL_ADMIN = 10      # Специальный Администратор
    PROJECT_LEAD = 11   # Руководитель проекта 
    OWNER = 12          # Владелец проекта

    @property
    def display_name(self) -> str:
        """Возвращает название ранга."""
        names = {
            AdminRank.PLAYER: "👤 Игрок",
            AdminRank.NEW_HELPER: "🟢 Стажер хелпер",
            AdminRank.HELPER: "🤝 Хелпер",
            AdminRank.SENIOR_HELPER: "⭐ Старший хелпер",
            AdminRank.MODERATOR: "🛡️ Модератор",
            AdminRank.SENIOR_MODERATOR: "⚔️ Старший модератор",
            AdminRank.ADMINISTRATOR: "⚙️ Администратор",
            AdminRank.SENIOR_ADMIN: "👑 Старший администратор",
            AdminRank.CHIEF_ADMIN: "⚜️ Главный администратор",
            AdminRank.CURATOR: "📊 Куратор",
            AdminRank.SPECIAL_ADMIN: "⚠️ Спецальный Администратор",
            AdminRank.PROJECT_LEAD: "👔 Руководитель проекта",
            AdminRank.OWNER: "👑 Владелец",
        }
        return names.get(self, "Неизвестная роль")

    @property
    def can_moderate(self) -> bool:
        """Проверяет, имеет ли ранг права модерации чатов/игроков."""
        return self >= AdminRank.MODERATOR

    @property
    def can_manage_server(self) -> bool:
        """Проверяет, имеет ли ранг административные права уровня сервера."""
        return self >= AdminRank.ADMINISTRATOR

    @property
    def is_owner_or_lead(self) -> bool:
        """Проверяет, является ли пользователь руководством проекта."""
        return self >= AdminRank.PROJECT_LEAD
        