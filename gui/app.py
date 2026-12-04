"""FileEncryptor main window: sidebar and three tabs."""

import customtkinter as ctk

from gui import theme
from gui.encryption_view import EncryptionView
from gui.history_view import HistoryView
from gui.statistics_view import StatisticsView

# (key, menu label, tab class)
NAVIGATION = (
    ("encryption", "Encryption / decryption", EncryptionView),
    ("history", "History", HistoryView),
    ("statistics", "Statistics", StatisticsView),
)


class App(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=theme.WINDOW_BG)
        self.title("FileEncryptor")
        self.geometry("1140x720")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=290, corner_radius=16, fg_color=theme.SURFACE)
        sidebar.grid(row=0, column=0, sticky="nsw", padx=(20, 10), pady=20)
        sidebar.pack_propagate(False)  # the sidebar does not shrink to the buttons' width
        ctk.CTkLabel(sidebar, text="FileEncryptor", font=theme.FONT_APP_TITLE, text_color=theme.TEXT_MAIN).pack(
            anchor="w", padx=20, pady=(24, 0))
        ctk.CTkLabel(sidebar, text="AES-192 CTR", font=theme.FONT_SMALL, text_color=theme.ACCENT).pack(
            anchor="w", padx=20, pady=(2, 16))

        content = ctk.CTkFrame(self, corner_radius=16, fg_color=theme.SURFACE)
        content.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=20)

        self.buttons: dict[str, ctk.CTkButton] = {}
        self.views: dict[str, ctk.CTkFrame] = {}
        for key, label, view_class in NAVIGATION:
            self.views[key] = view_class(content)
            self.buttons[key] = ctk.CTkButton(sidebar, text=label, anchor="w", height=42, corner_radius=8,
                                              font=theme.FONT_BODY, command=lambda k=key: self.show_view(k))
            self.buttons[key].pack(fill="x", padx=12, pady=3)
        self.show_view("encryption")

    def show_view(self, key: str) -> None:
        """Shows the selected tab and highlights its button; history and statistics are refreshed on the way."""
        for name, view in self.views.items():
            view.pack_forget()
            selected = name == key
            self.buttons[name].configure(
                fg_color=theme.ACCENT if selected else "transparent",
                hover_color=theme.ACCENT_HOVER if selected else theme.HOVER,
                text_color=theme.ACCENT_TEXT if selected else theme.TEXT_MAIN,
            )
        view = self.views[key]
        view.pack(fill="both", expand=True, padx=24, pady=24)
        if hasattr(view, "refresh"):
            view.refresh()
