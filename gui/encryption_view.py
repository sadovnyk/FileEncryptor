""""Encryption / decryption" tab: file selection, password, background thread run, progress.
The operation runs in a background thread so the window does not freeze.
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

MODES = {"Encryption": "encrypt", "Decryption": "decrypt"}
POLL_INTERVAL_MS = 50


class EncryptionView(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self._events: queue.Queue = queue.Queue()

        page_header(self, "File encryption / decryption",
                    "Encrypt and decrypt files with AES-192 CTR")

        form = ctk.CTkFrame(self, fg_color=theme.SURFACE_RAISED, corner_radius=12)
        form.pack(fill="x")
        form.grid_columnconfigure(1, weight=1)
        for row, text in enumerate(("Mode", "File", "Password", "Save as")):
            ctk.CTkLabel(form, text=text, font=theme.FONT_BODY, text_color=theme.TEXT_MAIN, width=120,
                         anchor="w").grid(row=row, column=0, sticky="w", padx=(16, 0), pady=8)

        self.mode = segmented(form, list(MODES), lambda _label: self._on_mode_changed())
        self.mode.grid(row=0, column=1, sticky="w", padx=16, pady=(16, 8))

        self.input_entry = entry(form, placeholder_text="Select a file")
        self.input_entry.grid(row=1, column=1, sticky="ew", padx=16, pady=8)
        secondary_button(form, "Browse…", self._browse_input, width=120).grid(row=1, column=2, padx=(0, 16))

        self.password_entry = entry(form, show="•", placeholder_text="Enter password")
        self.password_entry.grid(row=2, column=1, sticky="ew", padx=16, pady=8)
        self.show_button = secondary_button(form, "Show", self._toggle_password, width=120)
        self.show_button.grid(row=2, column=2, padx=(0, 16))

        self.output_entry = entry(form, placeholder_text="Output path")
        self.output_entry.grid(row=3, column=1, sticky="ew", padx=16, pady=(8, 16))
        secondary_button(form, "Change…", self._browse_output, width=120).grid(row=3, column=2, padx=(0, 16),
                                                                                pady=(8, 16))


        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", pady=(16, 0))
        actions.grid_columnconfigure(1, weight=1)
        self.start_button = primary_button(actions, "Encrypt", self._start, width=240)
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
        """The button label follows the mode; the output path is suggested again."""
        encrypt = MODES[self.mode.get()] == "encrypt"
        self.start_button.configure(text="Encrypt" if encrypt else "Decrypt")
        self._suggest_output()

    def _toggle_password(self) -> None:
        hidden = self.password_entry.cget("show") == "•"
        self.password_entry.configure(show="" if hidden else "•")
        self.show_button.configure(text="Hide" if hidden else "Show")

    def _browse_input(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Select a file")
        if path:
            self._set_text(self.input_entry, path)
            self._suggest_output()

    def _browse_output(self) -> None:
        path = filedialog.asksaveasfilename(parent=self, title="Save result as")
        if path:
            self._set_text(self.output_entry, path)

    def _suggest_output(self) -> None:
        """report.pdf → report.pdf.fenc when encrypting; report.pdf.fenc → report.pdf when decrypting."""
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
            self._show_status("Select a file and an output path, and enter a password.", theme.DANGER)
            return
        if not os.path.isfile(source):
            self._show_status("File not found.", theme.DANGER)
            return
        size = os.path.getsize(source)
        if mode == "encrypt" and size > MAX_FILE_SIZE:
            self._show_status(f"File is too large: {format_size(size)}. Maximum is {format_size(MAX_FILE_SIZE)}.",
                              theme.DANGER)
            return

        if os.path.normcase(os.path.abspath(source)) == os.path.normcase(os.path.abspath(target)):
            self._show_status("The output path is the same as the input file.", theme.DANGER)
            return
        if os.path.exists(target) and not messagebox.askyesno(
                "File already exists", f"File \"{os.path.basename(target)}\" already exists. Overwrite it?", parent=self):
            return

        self.password_entry.delete(0, "end")
        self.start_button.configure(state="disabled")
        self.progress.set(0)
        self.duration_label.configure(text="")
        self._show_status("In progress… 0%", theme.TEXT_MUTED)
        threading.Thread(target=self._work, args=(mode, source, target, password, size), daemon=True).start()
        self.after(POLL_INTERVAL_MS, self._poll)

    def _work(self, mode: str, source: str, target: str, password: str, size: int) -> None:
        """Background thread: encryption, then a history record. Widgets are not touched from here, only the queue."""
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
        """Main thread: takes progress (a number) and the result (a tuple) from the queue."""
        while not self._events.empty():
            event = self._events.get()
            if isinstance(event, tuple):
                self._finish(*event[1:])
                return
            self.progress.set(event)
            self._show_status(f"In progress… {event:.0%}", theme.TEXT_MUTED)
        self.after(POLL_INTERVAL_MS, self._poll)

    def _finish(self, mode: str, error: str | None, duration: float, target: str, history_saved: bool) -> None:
        self.start_button.configure(state="normal")
        if error:
            self.progress.set(0)
            text, color = f"Error: {error}", theme.DANGER
        else:
            action = "encrypted" if mode == "encrypt" else "decrypted"
            text, color = f"File successfully {action}: {os.path.basename(target)}", theme.SUCCESS
            self.duration_label.configure(text=f"Duration: {format_duration(duration)}")
        if not history_saved:
            text += "\nThe history record was not saved: the database is unavailable."
        self._show_status(text, color)

    def _show_status(self, text: str, color: str) -> None:
        self.status_label.configure(text=text, text_color=color)

    @staticmethod
    def _set_text(field: ctk.CTkEntry, text: str) -> None:
        field.delete(0, "end")
        field.insert(0, text)
        field.xview_moveto(1.0)  # show the end of the path, i.e. the file name
