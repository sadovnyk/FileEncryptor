"""Вкладка «Зашифрування / розшифрування»: вибір файлу, пароль, запуск у фоновому потоці, прогрес.
Операція виконується у фоновому потоці, щоб вікно не зависало.
"""

import os
import queue
import threading
import time
from tkinter import filedialog, messagebox

import customtkinter as ctk

from config import MAX_FILE_SIZE
from crypto.file_cipher import decrypt_file, encrypt_file
from database.operations import add_operation
from gui import theme
from gui.components import entry, page_header, primary_button, secondary_button, segmented
from gui.formatting import format_duration, format_size

MODES = {"Зашифрування": "encrypt", "Розшифрування": "decrypt"}
POLL_INTERVAL_MS = 50


class EncryptionView(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self._events: queue.Queue = queue.Queue()

        page_header(self, "Зашифрування / розшифрування файлів",
                    "Зашифрування та розшифрування файлів алгоритмом AES-192 CTR")

        form = ctk.CTkFrame(self, fg_color=theme.SURFACE_RAISED, corner_radius=12)
        form.pack(fill="x")
        form.grid_columnconfigure(1, weight=1)
        for row, text in enumerate(("Режим", "Файл", "Пароль", "Зберегти як")):
            ctk.CTkLabel(form, text=text, font=theme.FONT_BODY, text_color=theme.TEXT_MAIN, width=120,
                         anchor="w").grid(row=row, column=0, sticky="w", padx=(16, 0), pady=8)

        self.mode = segmented(form, list(MODES), lambda _label: self._on_mode_changed())
        self.mode.grid(row=0, column=1, sticky="w", padx=16, pady=(16, 8))

        self.input_entry = entry(form, placeholder_text="Оберіть файл")
        self.input_entry.grid(row=1, column=1, sticky="ew", padx=16, pady=8)
        secondary_button(form, "Обрати…", self._browse_input, width=120).grid(row=1, column=2, padx=(0, 16))

        self.password_entry = entry(form, show="•", placeholder_text="Введіть пароль")
        self.password_entry.grid(row=2, column=1, sticky="ew", padx=16, pady=8)
        self.show_button = secondary_button(form, "Показати", self._toggle_password, width=120)
        self.show_button.grid(row=2, column=2, padx=(0, 16))

        self.output_entry = entry(form, placeholder_text="Шлях до результату")
        self.output_entry.grid(row=3, column=1, sticky="ew", padx=16, pady=(8, 16))
        secondary_button(form, "Змінити…", self._browse_output, width=120).grid(row=3, column=2, padx=(0, 16),
                                                                                pady=(8, 16))


        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", pady=(16, 0))
        actions.grid_columnconfigure(1, weight=1)
        self.start_button = primary_button(actions, "Зашифрувати", self._start, width=240)
        self.start_button.grid(row=0, column=0, rowspan=2, sticky="nw")
        self.progress = ctk.CTkProgressBar(actions, height=10, progress_color=theme.ACCENT,
                                           fg_color=theme.SURFACE_RAISED)
        self.progress.set(0)
        self.progress.grid(row=0, column=1, sticky="ew", padx=(16, 0), pady=(8, 0))
        self.duration_label = ctk.CTkLabel(actions, text="", font=theme.FONT_SMALL, text_color=theme.TEXT_MUTED)
        self.duration_label.grid(row=0, column=2, sticky="e", padx=(16, 0), pady=(8, 0))
        self.status_label = ctk.CTkLabel(actions, text="", font=theme.FONT_BODY, anchor="w", justify="left",
                                         wraplength=520)
        self.status_label.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(16, 0), pady=(4, 0))

    def _on_mode_changed(self) -> None:
        """Підпис кнопки відповідає режиму; шлях результату пропонується заново."""
        encrypt = MODES[self.mode.get()] == "encrypt"
        self.start_button.configure(text="Зашифрувати" if encrypt else "Розшифрувати")
        self._suggest_output()

    def _toggle_password(self) -> None:
        hidden = self.password_entry.cget("show") == "•"
        self.password_entry.configure(show="" if hidden else "•")
        self.show_button.configure(text="Сховати" if hidden else "Показати")

    def _browse_input(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Оберіть файл")
        if path:
            self._set_text(self.input_entry, path)
            self._suggest_output()

    def _browse_output(self) -> None:
        path = filedialog.asksaveasfilename(parent=self, title="Зберегти результат як")
        if path:
            self._set_text(self.output_entry, path)

    def _suggest_output(self) -> None:
        """report.pdf → report.pdf.fenc при зашифруванні; report.pdf.fenc → report.pdf при розшифруванні."""
        source = self.input_entry.get().strip()
        if not source:
            return
        if MODES[self.mode.get()] == "encrypt":
            target = source + ".fenc"
        elif source.lower().endswith(".fenc"):
            target = source[:-len(".fenc")]
        else:
            root, ext = os.path.splitext(source)
            target = f"{root}_decrypted{ext}"
        self._set_text(self.output_entry, target)

    def _start(self) -> None:
        mode = MODES[self.mode.get()]
        source = self.input_entry.get().strip()
        target = self.output_entry.get().strip()
        password = self.password_entry.get()

        if not source or not target or not password:
            self._show_status("Оберіть файл, шлях збереження і введіть пароль.", theme.DANGER)
            return
        if not os.path.isfile(source):
            self._show_status("Файл не знайдено.", theme.DANGER)
            return
        size = os.path.getsize(source)
        if mode == "encrypt" and size > MAX_FILE_SIZE:
            self._show_status(f"Файл завеликий: {format_size(size)}. Максимум — {format_size(MAX_FILE_SIZE)}.",
                              theme.DANGER)
            return

        if os.path.normcase(os.path.abspath(source)) == os.path.normcase(os.path.abspath(target)):
            self._show_status("Шлях збереження збігається з вхідним файлом.", theme.DANGER)
            return
        if os.path.exists(target) and not messagebox.askyesno(
                "Файл уже існує", f"Файл «{os.path.basename(target)}» уже існує. Перезаписати його?", parent=self):
            return

        self.password_entry.delete(0, "end")
        self.start_button.configure(state="disabled")
        self.progress.set(0)
        self.duration_label.configure(text="")
        self._show_status("Виконується… 0 %", theme.TEXT_MUTED)
        threading.Thread(target=self._work, args=(mode, source, target, password, size), daemon=True).start()
        self.after(POLL_INTERVAL_MS, self._poll)

    def _work(self, mode: str, source: str, target: str, password: str, size: int) -> None:
        """Фоновий потік: шифрування, потім запис в історію. Віджети звідси не чіпаємо — лише черга."""
        operation = encrypt_file if mode == "encrypt" else decrypt_file
        error = None
        started = time.perf_counter()
        try:
            operation(source, target, password, self._events.put)
        except Exception as exc:
            error = str(exc) or type(exc).__name__
        duration = time.perf_counter() - started

        history_saved = True
        try:
            add_operation(os.path.basename(source), mode, size, round(duration * 1000),
                          "error" if error else "success", error)
        except Exception:
            history_saved = False
        self._events.put(("done", mode, error, duration, target, history_saved))

    def _poll(self) -> None:
        """Головний потік: забирає з черги прогрес (число) і результат (кортеж)."""
        while not self._events.empty():
            event = self._events.get()
            if isinstance(event, tuple):
                self._finish(*event[1:])
                return
            self.progress.set(event)
            self._show_status(f"Виконується… {event:.0%}", theme.TEXT_MUTED)
        self.after(POLL_INTERVAL_MS, self._poll)

    def _finish(self, mode: str, error: str | None, duration: float, target: str, history_saved: bool) -> None:
        self.start_button.configure(state="normal")
        if error:
            self.progress.set(0)
            text, color = f"Помилка: {error}", theme.DANGER
        else:
            action = "зашифровано" if mode == "encrypt" else "розшифровано"
            text, color = f"Файл успішно {action}: {os.path.basename(target)}", theme.SUCCESS
            self.duration_label.configure(text=f"Тривалість: {format_duration(duration)}")
        if not history_saved:
            text += "\nЗапис в історію не збережено: база даних недоступна."
        self._show_status(text, color)

    def _show_status(self, text: str, color: str) -> None:
        self.status_label.configure(text=text, text_color=color)

    @staticmethod
    def _set_text(field: ctk.CTkEntry, text: str) -> None:
        field.delete(0, "end")
        field.insert(0, text)
        field.xview_moveto(1.0)  # видно кінець шляху — назву файлу
