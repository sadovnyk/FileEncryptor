"""Вкладка «Історія»: таблиця операцій із PostgreSQL, фільтр за типом, сортування за датою, очищення."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from database.operations import clear_history, get_history
from gui import theme
from gui.components import page_header, secondary_button, segmented
from gui.formatting import format_duration, format_size

FILTERS = {"Усі": None, "Шифрування": "encrypt", "Розшифрування": "decrypt"}
OPERATION_NAMES = {"encrypt": "Шифрування", "decrypt": "Розшифрування"}
STATUS_NAMES = {"success": "Успішно", "error": "Помилка"}

COLUMNS = (
    ("date", "Дата і час", 190),
    ("file", "Файл", 240),
    ("operation", "Операція", 150),
    ("size", "Розмір", 120),
    ("duration", "Тривалість", 120),
    ("status", "Статус", 110),
)


class HistoryView(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self._newest_first = True

        page_header(self, "Історія операцій", "Журнал операцій шифрування та розшифрування")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 12))
        self.filter = segmented(toolbar, list(FILTERS), lambda _label: self.refresh())
        self.filter.pack(side="left")
        secondary_button(toolbar, "Очистити", self._clear, width=110, height=36,
                         border_color=theme.DANGER, text_color=theme.DANGER).pack(side="right")
        secondary_button(toolbar, "Оновити", self.refresh, width=110, height=36).pack(side="right", padx=(0, 10))
        self.count_label = ctk.CTkLabel(toolbar, text="", font=theme.FONT_SMALL, text_color=theme.TEXT_MUTED)
        self.count_label.pack(side="left", padx=16)

        self.error_label = ctk.CTkLabel(self, text="", font=theme.FONT_SMALL, text_color=theme.DANGER,
                                        anchor="w", justify="left", wraplength=700)
        self.error_label.pack(fill="x")

        self._build_table()

    def _build_table(self) -> None:
        # ttk.Treeview не масштабується CustomTkinter сам, тому розміри множимо на масштаб Windows.
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        font_px = -round(13 * scale)  # від'ємний розмір шрифту в Tk — пікселі
        style = ttk.Style(self)
        style.theme_use("clam")  # стандартна тема Windows ігнорує кольори
        style.configure("History.Treeview", background=theme.SURFACE_RAISED, fieldbackground=theme.SURFACE_RAISED,
                        foreground=theme.TEXT_MAIN, rowheight=round(30 * scale),
                        font=(theme.FONT_FAMILY, font_px), borderwidth=0)
        style.map("History.Treeview", background=[("selected", theme.ACCENT_DEEP)])
        style.configure("History.Treeview.Heading", background=theme.SURFACE, foreground=theme.TEXT_MUTED,
                        font=(theme.FONT_FAMILY, font_px, "bold"), relief="flat")
        style.map("History.Treeview.Heading", background=[("active", theme.HOVER)])

        frame = ctk.CTkFrame(self, fg_color=theme.SURFACE_RAISED, corner_radius=12)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in COLUMNS], show="headings", style="History.Treeview")
        for column, title, width in COLUMNS:
            self.tree.heading(column, text=title, anchor="w")
            self.tree.column(column, width=round(width * scale), anchor="w", stretch=column == "file")
        self.tree.heading("date", command=self._toggle_sort)  # клік по заголовку — змінити порядок
        self.tree.tag_configure("alt", background=theme.TABLE_ROW_ALT)
        self.tree.tag_configure("error", foreground=theme.DANGER)

        scrollbar = ctk.CTkScrollbar(frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", padx=4, pady=8)

    def refresh(self) -> None:
        """Перечитує історію з бази з поточним фільтром і сортуванням."""
        self.tree.heading("date", text="Дата і час " + ("▼" if self._newest_first else "▲"))
        self.tree.delete(*self.tree.get_children())
        try:
            rows = get_history(FILTERS[self.filter.get()], self._newest_first)
        except Exception as exc:
            self.count_label.configure(text="")
            self.error_label.configure(text=f"База даних недоступна: {exc}")
            return
        self.error_label.configure(text="")
        for index, (created_at, file_name, operation, size, duration_ms, status) in enumerate(rows):
            tags = ["alt"] if index % 2 else []
            if status == "error":
                tags.append("error")
            self.tree.insert("", "end", tags=tags, values=(
                created_at.astimezone().strftime("%d.%m.%Y %H:%M:%S"),
                file_name,
                OPERATION_NAMES.get(operation, operation),
                format_size(size),
                format_duration(duration_ms / 1000),
                STATUS_NAMES.get(status, status),
            ))
        self.count_label.configure(text=f"Записів: {len(rows)}")

    def _toggle_sort(self) -> None:
        self._newest_first = not self._newest_first
        self.refresh()

    def _clear(self) -> None:
        if not messagebox.askyesno("Очистити історію?", "Усі записи історії буде видалено без можливості "
                                   "відновлення.", parent=self):
            return
        try:
            clear_history()
        except Exception:
            pass  # refresh() нижче покаже, що база недоступна
        self.refresh()
