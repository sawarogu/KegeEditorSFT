"""Диалоги добавления / редактирования записи о ПО (Flet 1.0)."""

import flet as ft

from models import RegisteredSoftware
from constants import (
    LANG_DISPLAY_TO_INTERNAL,
    LANG_INTERNAL_TO_DISPLAY,
    TYPE_DISPLAY_TO_INTERNAL,
    TYPE_INTERNAL_TO_DISPLAY,
)

FIELD_WIDTH = 440


def _section(text: str) -> ft.Text:
    return ft.Text(
        text.upper(),
        size=11,
        weight=ft.FontWeight.W_600,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )


def open_add_edit_dialog(
    page: ft.Page,
    on_result,
    item: RegisteredSoftware | None = None,
):
    already_finished = [False]

    # --- Форма -----------------------------------------------------------
    type_dropdown = ft.Dropdown(
        label="Тип",
        width=FIELD_WIDTH,
        options=[ft.DropdownOption(text=d) for d in TYPE_DISPLAY_TO_INTERNAL],
        filled=True,
        border=ft.OutlineInputBorder(border_radius=8),
    )

    lang_checkboxes: dict[str, ft.Checkbox] = {}
    lang_row = ft.Row(wrap=True, spacing=4, run_spacing=4)
    for display in LANG_DISPLAY_TO_INTERNAL:
        cb = ft.Checkbox(label=display, value=False, disabled=True)
        lang_checkboxes[display] = cb
        lang_row.controls.append(cb)

    lang_container = ft.Container(
        content=lang_row,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=8,
        padding=10,
        width=FIELD_WIDTH,
    )

    name_field = ft.TextField(
        label="Название",
        width=FIELD_WIDTH,
        filled=True,
        border=ft.OutlineInputBorder(border_radius=8),
        autofocus=True,
    )
    version_field = ft.TextField(
        label="Версия",
        width=FIELD_WIDTH,
        filled=True,
        border=ft.OutlineInputBorder(border_radius=8),
    )
    error_text = ft.Text("", color=ft.Colors.ERROR, size=12, visible=False)

    def _refresh_lang_state():
        is_ide = TYPE_DISPLAY_TO_INTERNAL.get(type_dropdown.value) == "IDE"
        for cb in lang_checkboxes.values():
            cb.disabled = not is_ide
            if not is_ide:
                cb.value = False
        lang_container.bgcolor = None if is_ide else ft.Colors.with_opacity(0.05, ft.Colors.ON_SURFACE)

    def _on_type_change(e):
        _refresh_lang_state()
        page.update()

    type_dropdown.on_change = _on_type_change

    # --- Заполнение при редактировании ----------------------------------
    if item is not None:
        type_dropdown.value = (
            TYPE_INTERNAL_TO_DISPLAY.get(item.software_type)
            or list(TYPE_DISPLAY_TO_INTERNAL)[0]
        )
        name_field.value = item.name
        version_field.value = item.version
        for internal in (item.programming_language or "").split():
            display = LANG_INTERNAL_TO_DISPLAY.get(internal)
            if display and display in lang_checkboxes:
                lang_checkboxes[display].value = True
    else:
        type_dropdown.value = list(TYPE_DISPLAY_TO_INTERNAL)[0]

    # --- Сборка ----------------------------------------------------------
    dialog = ft.AlertDialog(
        title=ft.Row(
            [
                ft.Icon(
                    ft.Icons.ADD_CIRCLE_OUTLINE if item is None else ft.Icons.EDIT_NOTE,
                    color=ft.Colors.PRIMARY,
                    size=24,
                ),
                ft.Text(
                    "Добавить программу" if item is None else "Редактировать программу",
                    size=18,
                    weight=ft.FontWeight.W_600,
                ),
            ],
            spacing=10,
        ),
        content=ft.Container(
            width=460,
            content=ft.Column(
                [
                    _section("Тип программы"),
                    type_dropdown,
                    _section("Название"),
                    name_field,
                    _section("Версия"),
                    version_field,
                    _section("Языки программирования"),
                    lang_container,
                    error_text,
                ],
                spacing=8,
                tight=True,
                scroll=ft.ScrollMode.AUTO,
            ),
            padding=ft.Padding.only(top=4),
        ),
        actions=[
            ft.TextButton("Отмена", on_click=lambda e: _finish(None)),
            ft.FilledButton("Сохранить", on_click=lambda e: _on_ok()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )

    def _finish(result):
        if already_finished[0]:
            return
        already_finished[0] = True
        page.pop_dialog()
        on_result(result)

    def _on_ok():
        if not type_dropdown.value:
            _show_error("Выберите тип")
            return
        version = (version_field.value or "").strip()
        if not version:
            _show_error("Введите версию")
            return
        if not (name_field.value or "").strip():
            _show_error("Введите название")
            return

        software_type = TYPE_DISPLAY_TO_INTERNAL[type_dropdown.value]
        prog_lang = ""
        if software_type == "IDE":
            prog_lang = " ".join(
                LANG_DISPLAY_TO_INTERNAL[d]
                for d, cb in lang_checkboxes.items()
                if cb.value
            )

        _finish(RegisteredSoftware(
            id=item.id if item is not None else "",
            register_type=item.register_type if item is not None else "Dictionary",
            software_type=software_type,
            name=name_field.value.strip(),
            version=version,
            programming_language=prog_lang,
        ))

    def _show_error(msg: str):
        error_text.value = msg
        error_text.visible = True
        page.update()

    _refresh_lang_state()
    page.show_dialog(dialog)


def show_confirm_dialog(page: ft.Page, title: str, message: str, on_confirm):
    already_finished = [False]

    def _finish(result: bool):
        if already_finished[0]:
            return
        already_finished[0] = True
        page.pop_dialog()
        on_confirm(result)

    dialog = ft.AlertDialog(
        title=ft.Row(
            [
                ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.ERROR),
                ft.Text(title, weight=ft.FontWeight.W_600),
            ],
            spacing=10,
        ),
        content=ft.Text(message),
        actions=[
            ft.TextButton("Отмена", on_click=lambda e: _finish(False)),
            ft.FilledButton(
                "Удалить",
                on_click=lambda e: _finish(True),
                style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.WHITE),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )

    page.show_dialog(dialog)