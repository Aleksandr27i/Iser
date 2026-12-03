"""
app package — Управление инициализацией, зависимостями и жизненным циклом проекта ISER.
"""

from app.bootstrap import bootstrap_application
from app.lifecycle import run_application_lifecycle

__all__ = [
    "bootstrap_application",
    "run_application_lifecycle",
]
