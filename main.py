"""Редактор списка программ КЕГЭ — современный UI на Flet 1.0."""

import os
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse, unquote

import flet as ft

from models import RegisteredSoftware
from sft_io import decode_sft, encode_sft
from dialogs import open_add_edit_dialog, show_confirm_dialog
from constants import FILTER_ORDER, TYPE_META

# ---------------------------------------------------------------------------
# Путь к папке assets рядом с main.py
# ---------------------------------------------------------------------------
ASSETS = Path(__file__).parent / "assets"

# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def _normalize_path(raw) -> str:
    """Приводит то, что вернул FilePicker, к абсолютному строковому пути."""
    if raw is None:
        return ""
    if hasattr(raw, "path"):
        raw = raw.path
        if raw is None:
            return ""
    path = str(raw).strip()
    if not path:
        return ""

    # file:///home/user/file.sft → /home/user/file.sft
    if path.startswith("file://"):
        parsed = urlparse(path)
        path = unquote(parsed.path)

    # ~ → /home/user
    path = os.path.expanduser(path)

    # относительный путь → абсолютный от текущего CWD
    return os.path.abspath(path)



# ---------------------------------------------------------------------------
# Главное окно
# ---------------------------------------------------------------------------
class MainApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.cwd = Path.home()
        self.programs: list[RegisteredSoftware] = []
        self.selected: int | None = None
        self.current_filter: str | None = None
        self.search_query = ""
        self.dark_mode = False
        self.file_picker = ft.FilePicker()

        self._build_ui()
        self._refresh()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        page = self.page
        page.title = "Редактор списка программ КЕГЭ"
        page.padding = 0
        page.theme_mode = ft.ThemeMode.LIGHT
        page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)

        try:
            page.window.width = 1000
            page.window.height = 700
            page.window.min_width = 800
            page.window.min_height = 520
        except Exception:
            pass

        # ---- Header ----
        self.theme_btn = ft.IconButton(
            icon=ft.Icons.DARK_MODE,
            tooltip="Переключить тему",
            on_click=self._toggle_theme,
        )
        # --- Логотип для шапки ---
        header_logo: ft.Control
        logo_path = ASSETS / "logo.png"
        if logo_path.exists():
            try:
                
                header_logo = ft.Container(
                content=ft.Image(
                    src=str(logo_path),
                    width=60,
                    height=60,
                    fit=ft.BoxFit.CONTAIN,
                ),
                alignment=ft.Alignment.CENTER,
                padding=ft.Padding.only(bottom=12, top=4),
            )
            except Exception:
                header_logo = ft.Icon(ft.Icons.SCHOOL, color=ft.Colors.PRIMARY, size=28)
        else:
            header_logo = ft.Icon(ft.Icons.SCHOOL, color=ft.Colors.PRIMARY, size=28)

        header = ft.Container(
            content=ft.Row(
                [
                    header_logo,                     # ← вместо ft.Icon(ft.Icons.SCHOOL, ...)
                    ft.Text(
                        "Редактор списка программ КЕГЭ",
                        size=20,
                        weight=ft.FontWeight.W_600,
                    ),
                    ft.Container(expand=True),
                    self.theme_btn,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=20, vertical=12),
            border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
        )

        # ---- NavigationRail ----
        # --- Логотип в NavigationRail (leading) ---
        logo_path = ASSETS / "logo.png"
        rail_leading = None
        if logo_path.exists():
            rail_leading = ft.Container(
                content=ft.Image(
                    src=str(logo_path),
                    width=48,
                    height=48,
                    fit=ft.BoxFit.CONTAIN,
                ),
                alignment=ft.Alignment.CENTER,
                padding=ft.Padding.only(bottom=12, top=4),
            )

        self.nav_rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=90,
            group_alignment=-0.9,
            destinations=[
                ft.NavigationRailDestination(icon=ft.Icons.APPS,        label="Все"),
                ft.NavigationRailDestination(icon=ft.Icons.CODE,        label="IDE"),
                ft.NavigationRailDestination(icon=ft.Icons.EDIT_NOTE,   label="Текст"),
                ft.NavigationRailDestination(icon=ft.Icons.TABLE_CHART, label="Таблицы"),
            ],
            on_change=self._on_nav_change,
        )

        # ---- Toolbar ----
        TOOLBAR_HEIGHT = 48
        TOOLBAR_RADIUS = 8  
        self.search_field = ft.TextField(
            hint_text="Поиск по названию или версии…",
            prefix_icon=ft.Icons.SEARCH,
            border=ft.OutlineInputBorder(border_radius=TOOLBAR_RADIUS),
            filled=True,
            expand=True,
            height=TOOLBAR_HEIGHT,                       # ← фиксируем высоту
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=8),  # ← центрируем текст
            on_change=self._on_search,
        )

        self.save_btn = ft.OutlinedButton(
            "Сохранить",
            icon=ft.Icons.SAVE,
            on_click=self._on_save_file,
            disabled=True,
            height=TOOLBAR_HEIGHT,                       # ← та же высота
            style=ft.ButtonStyle(                     # ← радиус кнопки
                shape=ft.RoundedRectangleBorder(radius=TOOLBAR_RADIUS),
            ),
        )

        toolbar = ft.Row(
            [
                self.search_field,
                ft.OutlinedButton(
                    "Открыть",
                    icon=ft.Icons.FOLDER_OPEN,
                    on_click=self._on_open_file,
                    height=TOOLBAR_HEIGHT,               # ← та же высота
                    style=ft.ButtonStyle(                     # ← радиус кнопки
                        shape=ft.RoundedRectangleBorder(radius=TOOLBAR_RADIUS),
                    ),
                ),
                self.save_btn,
                ft.FilledButton(
                    "Добавить",
                    icon=ft.Icons.ADD,
                    on_click=self._on_add,
                    height=TOOLBAR_HEIGHT,               # ← та же высота
                    style=ft.ButtonStyle(                     # ← радиус кнопки
                        shape=ft.RoundedRectangleBorder(radius=TOOLBAR_RADIUS),
                    ),
                ),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,   # ← выравниваем по центру по вертикали
        )

        # ---- Stats ----
        self.stats_row = ft.Row(spacing=10)

        # ---- List / Empty ----
        self.list_view = ft.ListView(spacing=6, expand=True)
        self.content_area = ft.Container(expand=True)

        # ---- Action bar ----
        self.selection_label = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.edit_btn   = ft.TextButton("Изменить", icon=ft.Icons.EDIT,          on_click=self._on_edit,   disabled=True)
        self.delete_btn = ft.TextButton("Удалить",  icon=ft.Icons.DELETE_OUTLINE, on_click=self._on_delete, disabled=True,
                                        style=ft.ButtonStyle(color=ft.Colors.ERROR))
        action_bar = ft.Container(
            content=ft.Row(
                [
                    self.selection_label,
                    ft.Container(expand=True),
                    self.edit_btn,
                    self.delete_btn,
                ],
            ),
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
        )

        # ---- Right content ----
        main_column = ft.Column(
            [
                ft.Container(content=toolbar,      padding=ft.Padding(left=20, top=16, right=20, bottom=8)),
                ft.Container(content=self.stats_row, padding=ft.Padding.symmetric(horizontal=20, vertical=4)),
                ft.Container(content=self.content_area, padding=ft.Padding.symmetric(horizontal=20), expand=True),
                action_bar,
            ],
            spacing=0,
            expand=True,
        )

        page.add(
            ft.Column(
                [
                    header,
                    ft.Row(
                        [
                            self.nav_rail,
                            ft.VerticalDivider(width=1),
                            main_column,
                        ],
                        expand=True,
                        spacing=0,
                    ),
                ],
                spacing=0,
                expand=True,
            )
        )

    # ------------------------------------------------------------------
    # Тема / фильтр / поиск
    # ------------------------------------------------------------------
    def _toggle_theme(self, e):
        self.dark_mode = not self.dark_mode
        self.page.theme_mode = (
            ft.ThemeMode.DARK if self.dark_mode else ft.ThemeMode.LIGHT
        )
        self.theme_btn.icon = (
            ft.Icons.LIGHT_MODE if self.dark_mode else ft.Icons.DARK_MODE
        )
        self.page.update()

    def _on_nav_change(self, e):
        self.current_filter = FILTER_ORDER[e.control.selected_index]
        self._refresh()

    def _on_search(self, e):
        self.search_query = (e.control.value or "").lower()
        self._refresh()

    def _filtered(self) -> list[int]:
        result = []
        for idx, p in enumerate(self.programs):
            if self.current_filter and p.software_type != self.current_filter:
                continue
            if self.search_query:
                q = self.search_query
                if q not in p.name.lower() and q not in p.version.lower():
                    continue
            result.append(idx)
        return result

    # ------------------------------------------------------------------
    # Перерисовка
    # ------------------------------------------------------------------
    def _refresh(self):
        counts = {"all": len(self.programs)}
        for p in self.programs:
            counts[p.software_type] = counts.get(p.software_type, 0) + 1

        self.stats_row.controls = [
            self._stat_card("Всего", ft.Icons.APPS, ft.Colors.PRIMARY, counts["all"]),
            *[
                self._stat_card(
                    TYPE_META[t]["label"],
                    TYPE_META[t]["icon"],
                    TYPE_META[t]["color"],
                    counts.get(t, 0),
                )
                for t in ("IDE", "TextEditor", "Spreadsheet")
            ],
        ]

        filtered = self._filtered()
        if self.selected is not None and self.selected not in filtered:
            self.selected = None

        if not self.programs:
            self.content_area.content = self._empty_state(
                ft.Icons.INBOX_OUTLINED,
                "Программ пока нет",
                "Откройте .sft‑файл или добавьте запись вручную",
            )
        elif not filtered:
            self.content_area.content = self._empty_state(
                ft.Icons.SEARCH_OFF,
                "Ничего не найдено",
                "Измените запрос или фильтр",
            )
        else:
            self.list_view.controls = [self._build_row(idx) for idx in filtered]
            self.content_area.content = self.list_view

        has_selection = self.selected is not None
        self.selection_label.value = "Выбрано: 1" if has_selection else ""
        self.edit_btn.disabled   = not has_selection
        self.delete_btn.disabled = not has_selection
        self.save_btn.disabled   = not self.programs

        self.page.update()

    def _stat_card(self, label, icon, color, count) -> ft.Container:
        return ft.Container(
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Icon(icon, color=color, size=20),
                        bgcolor=ft.Colors.with_opacity(0.15, color),
                        border_radius=8,
                        padding=8,
                    ),
                    ft.Column(
                        [
                            ft.Text(str(count), size=20, weight=ft.FontWeight.BOLD),
                            ft.Text(label, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        spacing=0,
                    ),
                ],
                spacing=10,
            ),
            padding=10,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=10,
            expand=True,
        )

    def _empty_state(self, icon, title, subtitle) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                [
                    ft.Icon(icon, size=64, color=ft.Colors.OUTLINE),
                    ft.Text(title, size=16, weight=ft.FontWeight.W_500,
                            color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(subtitle, size=12, color=ft.Colors.OUTLINE),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            alignment=ft.Alignment.CENTER,
            expand=True,
        )

    def _build_row(self, idx: int) -> ft.Container:
        prog = self.programs[idx]
        meta = TYPE_META.get(prog.software_type, {"icon": ft.Icons.APPS, "color": ft.Colors.GREY})
        selected = idx == self.selected
        langs = prog.programming_language or "—"

        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(
                        ft.Icons.RADIO_BUTTON_CHECKED if selected else ft.Icons.RADIO_BUTTON_UNCHECKED,
                        color=ft.Colors.PRIMARY if selected else ft.Colors.OUTLINE,
                        size=20,
                    ),
                    ft.Container(
                        content=ft.Icon(meta["icon"], color=meta["color"], size=18),
                        bgcolor=ft.Colors.with_opacity(0.15, meta["color"]),
                        border_radius=6,
                        padding=6,
                    ),
                    ft.Column(
                        [
                            ft.Text(prog.name or "(без названия)",
                                    weight=ft.FontWeight.W_500, size=14),
                            ft.Text(langs, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Text(f"v{prog.version}", size=12,
                                        color=ft.Colors.ON_SURFACE_VARIANT),
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.ON_SURFACE),
                        border_radius=4,
                    ),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.PRIMARY) if selected else None,
            border=ft.Border.all(
                1, ft.Colors.PRIMARY if selected else ft.Colors.OUTLINE_VARIANT
            ),
            border_radius=10,
            ink=True,
            on_click=lambda e, i=idx: self._toggle_selection(i),
        )

    def _toggle_selection(self, idx: int):
        self.selected = None if self.selected == idx else idx
        self._refresh()

    # ------------------------------------------------------------------
    # Файлы
    # ------------------------------------------------------------------
    
    def _collect_in_tree_order(self) -> list[RegisteredSoftware]:
        """Все программы в текущем порядке списка (для нумерации id при сохранении)."""
        return list(self.programs)

    def _dialog_dir(self) -> str:
        """Существующий каталог для стартовой папки диалога."""
        if self.cwd.is_dir():
            return str(self.cwd)
        return str(Path.home())

    async def _on_open_file(self, e):
        files = await self.file_picker.pick_files(
            dialog_title="Выберите SFT файл",
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["sft"],
            initial_directory=self._dialog_dir(),
        )
        if not files:
            return

        path = _normalize_path(files[0])
        print(f"[pick_files] normalized = {path!r}")
        if not path:
            self._show_error("Не удалось получить путь к выбранному файлу")
            return

        try:
            self.programs = decode_sft(path)
            self.cwd = Path(path).parent
            self.selected = None
            self._refresh()
            self._show_snack(f"Загружено программ: {len(self.programs)}")
        except Exception as exc:
            self._show_error(
                f"Не удалось прочитать файл: {type(exc).__name__}: {exc}\n\nПуть: {path}"
            )

    async def _on_save_file(self, e):
        result = await self.file_picker.save_file(
            dialog_title="Сохранить файл как…",
            file_name=f"SOFT_KEGE_NEW_{datetime.now():%Y%m%d}.sft",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["sft"],
            initial_directory=self._dialog_dir(),
        )

        # отладка: всегда видно, что вернул FilePicker
        print(f"[save_file] raw = {result!r}")
        path = _normalize_path(result)
        print(f"[save_file] normalized = {path!r}")

        # Пользователь отменил диалог — это не ошибка.
        if not path:
            return

        # если пользователь ввёл имя без расширения — добавим .sft
        if not path.lower().endswith(".sft"):
            path += ".sft"

        parent = Path(path).parent
        if not parent.is_dir():
            self._show_error(f"Каталог не существует:\n{parent}")
            return

        # Перенумерация перед записью, чтобы id шли подряд в порядке списка.
        all_programs = self._collect_in_tree_order()
        for i, p in enumerate(all_programs, start=1):
            p.id = str(i)

        try:
            encode_sft(all_programs, path)
            self.cwd = parent
            self._show_snack(f"Сохранено: {path}")
        except Exception as exc:
            import traceback
            traceback.print_exc()                     # ← видно в терминале
            print(f"[save_file] FAIL path={path!r}")
            self._show_error(
                f"Ошибка записи: {type(exc).__name__}: {exc}\n\nПуть: {path}"
            )
    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def _on_add(self, e):
        def handle(result):
            if result is not None:
                self.programs.append(result)
                self._refresh()
                self._show_snack(f"Добавлено: {result.name}")
        open_add_edit_dialog(self.page, handle)

    def _on_edit(self, e):
        if self.selected is None:
            return
        idx = self.selected
        def handle(result):
            if result is not None:
                self.programs[idx] = result
                self._refresh()
        open_add_edit_dialog(self.page, handle, item=self.programs[idx])

    def _on_delete(self, e):
        if self.selected is None:
            return
        idx = self.selected
        name = self.programs[idx].name or "(без названия)"
        def handle(confirmed):
            if not confirmed:
                return
            del self.programs[idx]
            self.selected = None
            self._refresh()
        show_confirm_dialog(
            self.page,
            "Удаление",
            f"Удалить запись «{name}»?",
            handle,
        )

    # ------------------------------------------------------------------
    # SnackBar
    # ------------------------------------------------------------------
    def _show_snack(self, msg):
        self.page.show_dialog(ft.SnackBar(content=ft.Text(msg), duration=2500))

    def _show_error(self, msg):
        self.page.show_dialog(
            ft.SnackBar(
                content=ft.Text(msg, color=ft.Colors.WHITE),
                bgcolor=ft.Colors.ERROR,
            )
        )


def main(page: ft.Page):
    MainApp(page)


if __name__ == "__main__":
    ft.run(main)