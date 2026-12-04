""""Statistics" tab: six metrics computed by a single SQL query in PostgreSQL."""

import customtkinter as ctk

from database.operations import get_statistics
from gui import theme
from gui.components import page_header, secondary_button
from gui.formatting import format_duration, format_size

TILE_TITLES = (
    "Total operations", "Successful encryptions", "Successful decryptions",
    "Errors", "Data processed", "Average duration",
)
NO_VALUE = "—"


class StatisticsView(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        page_header(self, "Statistics", "Summary metrics for all recorded operations")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 12))
        secondary_button(toolbar, "Refresh", self.refresh, width=110, height=36).pack(side="left")
        self.info_label = ctk.CTkLabel(toolbar, text="", font=theme.FONT_SMALL, text_color=theme.TEXT_MUTED,
                                       anchor="w", justify="left", wraplength=650)
        self.info_label.pack(side="left", fill="x", padx=16)

        tiles = ctk.CTkFrame(self, fg_color="transparent")
        tiles.pack(fill="x")
        self.values: list[ctk.CTkLabel] = []
        for index, title in enumerate(TILE_TITLES):
            tile = ctk.CTkFrame(tiles, fg_color=theme.SURFACE_RAISED, corner_radius=12)
            tile.grid(row=index // 3, column=index % 3, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(tile, text=title, font=theme.FONT_SMALL, text_color=theme.TEXT_MUTED).pack(
                anchor="w", padx=16, pady=(16, 2))
            value = ctk.CTkLabel(tile, text=NO_VALUE, font=theme.FONT_STAT_VALUE, text_color=theme.ACCENT)
            value.pack(anchor="w", padx=16, pady=(0, 16))
            self.values.append(value)
        for column in range(3):
            tiles.grid_columnconfigure(column, weight=1, uniform="tiles")

        ctk.CTkLabel(self, text="Data volume and average duration count only successful operations.",
                     font=theme.FONT_SMALL, text_color=theme.TEXT_MUTED).pack(anchor="w", pady=(8, 0))

    def refresh(self) -> None:
        try:
            total, encrypted, decrypted, errors, total_bytes, avg_ms = get_statistics()
        except Exception as exc:
            for label in self.values:
                label.configure(text=NO_VALUE)
            self.info_label.configure(text=f"Database unavailable: {exc}", text_color=theme.DANGER)
            return
        texts = (
            str(total), str(encrypted), str(decrypted), str(errors), format_size(int(total_bytes)),
            NO_VALUE if avg_ms is None else format_duration(float(avg_ms) / 1000),
        )
        for label, text in zip(self.values, texts):
            label.configure(text=text)
        self.info_label.configure(text="", text_color=theme.TEXT_MUTED)
