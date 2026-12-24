"""Модель данных для редактора списка программ КЕГЭ."""

from dataclasses import dataclass

@dataclass
class RegisteredSoftware:
    """Класс, представляющий запись о программном обеспечении."""
    id: str = ""
    register_type: str = "Dictionary"
    software_type: str = ""
    name: str = ""
    version: str = ""
    programming_language: str = ""