"""Общие справочники типов ПО и языков программирования."""

import flet as ft

# Внутренний код типа → метаданные для UI.
TYPE_META = {
    "IDE": {
        "label": "Среды разработки",
        "icon": ft.Icons.CODE,
        "color": ft.Colors.BLUE,
    },
    "TextEditor": {
        "label": "Текстовые процессоры",
        "icon": ft.Icons.EDIT_NOTE,
        "color": ft.Colors.GREEN,
    },
    "Spreadsheet": {
        "label": "Редакторы таблиц",
        "icon": ft.Icons.TABLE_CHART,
        "color": ft.Colors.ORANGE,
    },
}

# Порядок фильтров в NavigationRail: первый элемент — «Все».
FILTER_ORDER = [None, "IDE", "TextEditor", "Spreadsheet"]

TYPE_DISPLAY_TO_INTERNAL = {
    meta["label"]: internal for internal, meta in TYPE_META.items()
}
TYPE_INTERNAL_TO_DISPLAY = {
    internal: meta["label"] for internal, meta in TYPE_META.items()
}

LANG_DISPLAY_TO_INTERNAL = {
    "C#": "CSharp",
    "C++": "CPlusPlus",
    "Java": "Java",
    "Python": "Python",
    "Pascal": "Pascal",
}
LANG_INTERNAL_TO_DISPLAY = {
    internal: display for display, internal in LANG_DISPLAY_TO_INTERNAL.items()
}
