"""
domain/value_objects/skills.py — Объект-значение навыков и умений в ISER.
Определяет неизменяемую структуру навыков персонажа, расчет прогресса уровней 
умений и проверку порогов владения (proficiency checks).
"""

from dataclasses import dataclass, field
from typing import Dict, Self


@dataclass(frozen=True, slots=True)
class SkillInfo:
    """Неизменяемые данные о конкретном навыке персонажа."""
    level: int = 1
    experience: int = 0
    max_level: int = 100

    def next_level_exp(self) -> int:
        """Рассчитывает требуемый опыт для перехода на следующий уровень навыка."""
        # Прогрессивная нелинейная шкала: базово 500 * текущий уровень
        return self.level * 500


@dataclass(frozen=True, slots=True)
class CharacterSkills:
    """
    Неизменяемый (Immutable) объект-значение набора навыков персонажа.
    Содержит карту навыков (например, "hacking", "shooting", "strength", "charisma").
    """
    skills: Dict[str, SkillInfo] = field(default_factory=dict)

    def get_skill_level(self, skill_name: str) -> int:
        """Возвращает уровень указанного навыка (по умолчанию 1)."""
        skill = self.skills.get(skill_name)
        return skill.level if skill else 1

    def get_skill_exp(self, skill_name: str) -> int:
        """Возвращает текущий опыт указанного навыка."""
        skill = self.skills.get(skill_name)
        return skill.experience if skill else 0

    def add_skill_experience(self, skill_name: str, amount: int) -> tuple[Self, bool]:
        """
        Добавляет опыт в навык. Возвращает новый экземпляр CharacterSkills 
        и флаг `is_leveled_up`, если произошло повышение уровня навыка.
        """
        if amount <= 0:
            return self, False

        current_skill = self.skills.get(skill_name, SkillInfo())
        
        if current_skill.level >= current_skill.max_level:
            return self, False  д достигнут кап уровня

        new_exp = current_skill.experience + amount
        required_exp = current_skill.next_level_exp()
        
        new_level = current_skill.level
        is_leveled_up = False

        # Проверка на повышение уровня (возможно, на несколько уровней сразу)
        while new_exp >= required_exp and new_level < current_skill.max_level:
            new_exp -= required_exp
            new_level += 1
            is_leveled_up = True
            # Пересчитываем порог для следующего уровня, если нужно, 
            # или используем текущий шаг
            required_exp = new_level * 500

        # Если уперлись в максимум, сбрасываем лишний опыт
        if new_level >= current_skill.max_level:
            new_exp = min(new_exp, required_exp)

        updated_skill = SkillInfo(
            level=new_level,
            experience=new_exp,
            max_level=current_skill.max_level
        )

        # Создаем новый словарь навыков (сохраняя immutability)
        new_skills_map = dict(self.skills)
        new_skills_map[skill_name] = updated_skill

        return CharacterSkills(skills=new_skills_map), is_leveled_up

    def check_skill_check(self, skill_name: str, difficulty_threshold: int) -> bool:
        """
        Проверка навыка на успех (Skill Check). 
        Сравнивает уровень навыка с порогом сложности проверки.
        """
        level = self.get_skill_level(skill_name)
        return level >= difficulty_threshold

    def __str__(self) -> str:
        if not self.skills:
        # Форматируем красивый вывод навыков
            return "Навыки отсутствуют"
        items = [f"{name}: ур. {info.level}" for name, info in self.skills.items()]
        return ", ".join(items)
        