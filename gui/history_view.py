""""History" tab: operations table from PostgreSQL, filter by type, sort by date, clearing."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from database.operations import clear_history, get_history
from gui import theme
from gui.components import page_header, secondary_button, segmented
from gui.formatting import format_duration, format_size

FILTERS = {"All": None, "Encryption": "encrypt", "Decryption": "decrypt"}
OPERATION_NAMES = {"encrypt": "Encryption", "decrypt": "Decryption"}
STATUS_NAMES = {"success": "Success", "error": "Error"}

COLUMNS = (
    ("date", "Date and time", 190),
    ("file", "File", 240),
    ("operation", "Operation", 150),
    ("size", "Size", 120),
    ("duration", "Duration", 120),
    ("status", "Status", 110),
)


class HistoryView(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self._newest_first = True

        page_header(self, "Operation history", "Log of encryption and decryption operations")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 12))
        self.filter = segmented(toolbar, list(FILTERS), lambda _label: self.refresh())
        self.filter.pack(side="left")
        secondary_button(toolbar, "Clear", self._clear, width=110, height=36,
                         border_color=theme.DANGER, text_color=theme.DANGER).pack(side="right")
        secondary_button(toolbar, "Refresh", self.refresh, width=110, height=36).pack(side="right", padx=(0, 10))
        self.count_label = ctk.CTkLabel(toolbar, text="", font=theme.FONT_SMALL, text_color=theme.TEXT_MUTED)
        self.count_label.pack(side="left", padx=16)

        self.error_label = ctk.CTkLabel(self, text="", font=theme.FONT_SMALL, text_color=theme.DANGER,
                                        anchor="w", justify="left", wraplength=700)
        self.error_label.pack(fill="x")

        self._build_table()

    def _build_table(self) -> None:
        # CustomTkinter does not scale ttk.Treeview itself, so sizes are multiplied by the Windows scale.
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        font_px = -round(13 * scale)  # a negative font size in Tk means pixels
        style = ttk.Style(self)
        style.theme_use("clam")  # the default Windows theme ignores colors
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
        self.tree.heading("date", command=self._toggle_sort)  # clicking the header toggles the order
        self.tree.tag_configure("alt", background=theme.TABLE_ROW_ALT)
        self.tree.tag_configure("error", foreground=theme.DANGER)

        scrollbar = ctk.CTkScrollbar(frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", padx=4, pady=8)

    def refresh(self) -> None:
        """Reloads the history from the database with the current filter and sorting."""
        self.tree.heading("date", text="Date and time " + ("▼" if self._newest_first else "▲"))
        self.tree.delete(*self.tree.get_children())
        try:
            rows = get_history(FILTERS[self.filter.get()], self._newest_first)
        except Exception as exc:
            self.count_label.configure(text="")
            self.error_label.configure(text=f"Database unavailable: {exc}")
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
        self.count_label.configure(text=f"Records: {len(rows)}")

    def _toggle_sort(self) -> None:
        self._newest_first = not self._newest_first
        self.refresh()

    def _clear(self) -> None:
        if not messagebox.askyesno("Clear history?", "All history records will be deleted "
                                   "permanently.", parent=self):
            return
        try:
            clear_history()
        except Exception:
            pass  # refresh() below will show that the database is unavailable
        self.refresh()
