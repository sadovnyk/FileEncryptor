"""Consistently styled widgets for all tabs."""

import customtkinter as ctk

from gui import theme


def page_header(master, title: str, subtitle: str) -> None:
    """Tab title and a short description below it."""
    ctk.CTkLabel(master, text=title, font=theme.FONT_PAGE_TITLE, text_color=theme.TEXT_MAIN).pack(anchor="w")
    ctk.CTkLabel(master, text=subtitle, font=theme.FONT_BODY, text_color=theme.TEXT_MUTED).pack(
        anchor="w", pady=(4, 16))


def primary_button(master, text: str, command, **kwargs) -> ctk.CTkButton:
    """Purple primary action button."""
    return ctk.CTkButton(master, text=text, command=command, height=42, corner_radius=8, font=theme.FONT_BODY,
                         fg_color=theme.ACCENT, hover_color=theme.ACCENT_HOVER, text_color=theme.ACCENT_TEXT,
                         text_color_disabled=theme.TEXT_MUTED, **kwargs)


def secondary_button(master, text: str, command, **kwargs) -> ctk.CTkButton:
    """Transparent button with a border."""
    options = dict(height=40, corner_radius=8, font=theme.FONT_BODY, fg_color="transparent",
                   hover_color=theme.HOVER, border_width=1, border_color=theme.BORDER, text_color=theme.TEXT_MAIN)
    options.update(kwargs)
    return ctk.CTkButton(master, text=text, command=command, **options)


def entry(master, **kwargs) -> ctk.CTkEntry:
    return ctk.CTkEntry(master, height=40, corner_radius=8, font=theme.FONT_BODY, border_color=theme.BORDER,
                        text_color=theme.TEXT_MAIN, **kwargs)


def segmented(master, values: list[str], command) -> ctk.CTkSegmentedButton:
    """Option switch (mode, filter). The first option is selected initially."""
    selector = ctk.CTkSegmentedButton(
        master, values=values, command=command, height=36, corner_radius=8, font=theme.FONT_BODY,
        fg_color=theme.SURFACE_RAISED, unselected_color=theme.SURFACE_RAISED, unselected_hover_color=theme.HOVER,
        selected_color=theme.ACCENT_DEEP, selected_hover_color=theme.ACCENT_DEEP, text_color=theme.TEXT_MAIN,
    )
    selector.set(values[0])
    return selector
