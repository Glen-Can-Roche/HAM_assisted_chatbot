import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import importlib
import os
import threading
from datetime import datetime

from chatbot import get_api_usage, handle_query, set_save_gemini_qa
from gemini_client import has_gemini_api_key
from local_rag import is_ollama_available
from env_config import save_gemini_settings
from morse_audio import (
    analyze_wav_noise_warning,
    audio_to_text_wav,
    morse_to_text,
    text_to_morse,
    text_to_speech_wav,
)
from qso_logbook import (
    add_exchange_entry,
    add_qso_entry,
    export_logbook,
    filter_qso_entries,
    import_logbook,
    list_qso_entries,
)
from net_control import (
    add_net_checkin,
    close_net_session,
    create_net_session,
    export_net_session_text,
    list_net_sessions,
    update_checkin_status,
)
from repeater_directory import add_repeater, build_memory_card, filter_repeaters
from propagation import estimate_grayline_utc, recommend_bands
from contest_assistant import (
    create_contest_session,
    estimate_qso_rate_per_hour,
    is_duplicate_callsign,
    list_contest_sessions,
    log_contest_contact,
)
from qsl_awards import add_qsl_record, award_progress, list_qsl_records, mark_qsl_status


def create_root_window():
    try:
        tkdnd = importlib.import_module("tkinterdnd2")
        return tkdnd.TkinterDnD.Tk()
    except Exception:
        return tk.Tk()


class ChatbotGUI:
    COLORS = {
        "bg": "#0f1218",
        "surface": "#161b24",
        "panel": "#1d2430",
        "input": "#121722",
        "input_hint": "#6f8196",
        "primary": "#2f7efb",
        "primary_hover": "#5295ff",
        "secondary": "#233047",
        "muted": "#8da0b8",
        "text": "#e7edf7",
        "success": "#2fbf71",
        "warning": "#ffb454",
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Ham Radio Assistant")
        self.root.geometry("920x680")
        self.root.minsize(800, 600)
        self.root.configure(bg=self.COLORS["bg"])
        self.last_user_message = ""
        self.last_bot_message = ""
        self.quick_action_buttons = []
        self.has_placeholder = False
        self._status_anim_job = None
        self._status_anim_text = ""
        self._compact_mode = False
        self.save_to_library_var = tk.BooleanVar(value=True)
        set_save_gemini_qa(True)

        self._build_layout()
        self._refresh_ai_status()
        self._set_footer_status("Ready")
        self.root.bind("<Configure>", self._on_window_resize)

        welcome = "Welcome aboard. Ask me about Q-codes, bands, CQ, or etiquette."
        self.add_message("Bot", welcome)

    def _build_layout(self):
        self.root_pad = tk.Frame(self.root, bg=self.COLORS["bg"])
        self.root_pad.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        self._build_header(self.root_pad)
        self._build_quick_actions(self.root_pad)

        # Keep the input box pinned at the bottom even when the chat expands.
        self.bottom_panel = tk.Frame(self.root_pad, bg=self.COLORS["bg"])
        self.bottom_panel.pack(side=tk.BOTTOM, fill=tk.X)

        self._build_input_bar(self.bottom_panel)
        self._build_footer(self.bottom_panel)
        self._build_chat_panel(self.root_pad)

    def _build_header(self, parent):
        header = tk.Frame(parent, bg=self.COLORS["surface"], highlightthickness=1, highlightbackground="#283243")
        header.pack(fill=tk.X, pady=(0, 10))

        title_wrap = tk.Frame(header, bg=self.COLORS["surface"])
        title_wrap.pack(side=tk.LEFT, padx=14, pady=12)

        tk.Label(
            title_wrap,
            text="HAM RADIO ASSISTANT",
            bg=self.COLORS["surface"],
            fg=self.COLORS["text"],
            font=("Segoe UI Semibold", 13),
        ).pack(anchor="w")

        tk.Label(
            title_wrap,
            text="Local-first with optional Gemini support",
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(2, 0))

        self.status_badge = tk.Label(
            header,
            text="AI OFF",
            bg="#2a2230",
            fg=self.COLORS["warning"],
            font=("Segoe UI Semibold", 10),
            padx=10,
            pady=6,
        )
        self.status_badge.pack(side=tk.RIGHT, padx=12, pady=12)

        tools_button = tk.Button(
            header,
            text="Morse & Audio Tools",
            command=self.open_morse_audio_dialog,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        tools_button.pack(side=tk.RIGHT, padx=(0, 8), pady=12)
        self._attach_hover_effect(tools_button, "#2a3448", "#3a4a66")

        logbook_button = tk.Button(
            header,
            text="QSO Logbook",
            command=self.open_qso_logbook_dialog,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        logbook_button.pack(side=tk.RIGHT, padx=(0, 8), pady=12)
        self._attach_hover_effect(logbook_button, "#2a3448", "#3a4a66")

        ops_button = tk.Button(
            header,
            text="Ops Toolkit",
            command=self.open_ops_toolkit_dialog,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        ops_button.pack(side=tk.RIGHT, padx=(0, 8), pady=12)
        self._attach_hover_effect(ops_button, "#2a3448", "#3a4a66")

    def _build_quick_actions(self, parent):
        quick = tk.Frame(parent, bg=self.COLORS["bg"])
        quick.pack(fill=tk.X, pady=(0, 10))

        actions = [
            "What is QTH?",
            "Band recommendations",
            "CQ example",
            "Radio etiquette",
            "Regional rules for India",
            "Callsign reply template",
        ]

        for text in actions:
            button = tk.Button(
                quick,
                text=text,
                command=lambda q=text: self._send_quick_prompt(q),
                bg=self.COLORS["secondary"],
                fg=self.COLORS["text"],
                activebackground="#2b3650",
                activeforeground=self.COLORS["text"],
                relief=tk.FLAT,
                bd=0,
                font=("Segoe UI", 9),
                padx=10,
                pady=6,
                cursor="hand2",
            )
            button.pack(side=tk.LEFT, padx=(0, 8))
            self.quick_action_buttons.append(button)
            self._attach_hover_effect(button, self.COLORS["secondary"], "#2d4162")

    def _build_chat_panel(self, parent):
        panel = tk.Frame(parent, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2a3549")
        panel.pack(fill=tk.BOTH, expand=True)

        self.chat_area = scrolledtext.ScrolledText(
            panel,
            wrap=tk.WORD,
            font=("Segoe UI", 11),
            bg=self.COLORS["panel"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=16,
            pady=14,
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True)
        self.chat_area.config(state=tk.DISABLED)
        self._configure_chat_tags()

    def _build_input_bar(self, parent):
        input_frame = tk.Frame(parent, bg=self.COLORS["surface"], highlightthickness=1, highlightbackground="#283243")
        input_frame.pack(fill=tk.X, pady=(10, 0))

        self.user_input = tk.Entry(
            input_frame,
            font=("Segoe UI", 12),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
        )
        self.user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=10)
        self.user_input.bind("<Return>", self.send_message)
        self.user_input.bind("<FocusIn>", self._clear_placeholder)
        self.user_input.bind("<FocusOut>", self._apply_placeholder)

        self.save_library_check = tk.Checkbutton(
            input_frame,
            text="Save Gemini to library",
            variable=self.save_to_library_var,
            command=self._toggle_save_library,
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            activebackground=self.COLORS["surface"],
            activeforeground=self.COLORS["text"],
            selectcolor=self.COLORS["surface"],
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.save_library_check.pack(side=tk.RIGHT, padx=(0, 8), pady=8)

        self.settings_button = tk.Button(
            input_frame,
            text="Settings",
            command=self.open_settings_dialog,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        )
        self.settings_button.pack(side=tk.RIGHT, padx=(0, 8), pady=8)
        self._attach_hover_effect(self.settings_button, "#2a3448", "#3a4a66")

        self.send_button = tk.Button(
            input_frame,
            text="Send",
            command=self.send_message,
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=14,
            pady=7,
            cursor="hand2",
        )
        self.send_button.pack(side=tk.RIGHT, padx=(0, 8), pady=8)
        self._attach_hover_effect(self.send_button, self.COLORS["primary"], self.COLORS["primary_hover"])

        self.save_qso_button = tk.Button(
            input_frame,
            text="Save Last Exchange",
            command=self.save_last_exchange,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        )
        self.save_qso_button.pack(side=tk.RIGHT, padx=(0, 8), pady=8)
        self._attach_hover_effect(self.save_qso_button, "#2a3448", "#3a4a66")

        self._apply_placeholder()
        self.root.bind("<Control-Return>", self.send_message)
        self.root.bind("<Escape>", lambda _: self.user_input.delete(0, tk.END))

    def _build_footer(self, parent):
        footer = tk.Frame(parent, bg=self.COLORS["bg"])
        footer.pack(fill=tk.X, pady=(8, 0))

        self.footer_status = tk.Label(
            footer,
            text="Ready",
            bg=self.COLORS["bg"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9),
        )
        self.footer_status.pack(side=tk.LEFT)

        tk.Label(
            footer,
            text="Ctrl+Enter Send  |  Esc Clear",
            bg=self.COLORS["bg"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9),
        ).pack(side=tk.RIGHT)

    def _set_footer_status(self, text):
        if hasattr(self, "footer_status"):
            self.footer_status.config(text=text)

    def _toggle_save_library(self):
        set_save_gemini_qa(self.save_to_library_var.get())

    def _attach_hover_effect(self, widget, normal_bg, hover_bg):
        def on_enter(event):
            if str(widget.cget("state")) != tk.DISABLED:
                widget.config(bg=hover_bg)

        def on_leave(event):
            if str(widget.cget("state")) != tk.DISABLED:
                widget.config(bg=normal_bg)

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def _start_status_animation(self, base_text):
        self._stop_status_animation()
        self._status_anim_text = base_text

        def tick(step=0):
            dots = "." * (step % 4)
            self._set_footer_status(f"{self._status_anim_text}{dots}")
            self._status_anim_job = self.root.after(350, lambda: tick(step + 1))

        tick()

    def _stop_status_animation(self):
        if self._status_anim_job is not None:
            self.root.after_cancel(self._status_anim_job)
            self._status_anim_job = None

    def _on_window_resize(self, event):
        if event.widget is not self.root:
            return

        compact = event.width < 860
        if compact == self._compact_mode:
            return

        self._compact_mode = compact
        if compact:
            self.root_pad.pack_configure(padx=10, pady=10)
            for button in self.quick_action_buttons:
                button.config(font=("Segoe UI", 8), padx=8, pady=5)
            self.user_input.config(font=("Segoe UI", 11))
            self._set_footer_status("Ready (compact)")
        else:
            self.root_pad.pack_configure(padx=16, pady=16)
            for button in self.quick_action_buttons:
                button.config(font=("Segoe UI", 9), padx=10, pady=6)
            self.user_input.config(font=("Segoe UI", 12))
            self._set_footer_status("Ready")

    def _dialog_header(self, parent, title, subtitle):
        header = tk.Frame(parent, bg=self.COLORS["surface"], highlightthickness=1, highlightbackground="#2b3648")
        header.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            header,
            text=title,
            bg=self.COLORS["surface"],
            fg=self.COLORS["text"],
            font=("Segoe UI Semibold", 12),
        ).pack(anchor="w", padx=12, pady=(10, 2))

        tk.Label(
            header,
            text=subtitle,
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=12, pady=(0, 10))

    def _apply_placeholder(self, event=None):
        if self.user_input.get().strip():
            return
        self.has_placeholder = True
        self.user_input.delete(0, tk.END)
        self.user_input.insert(0, "Ask about bands, Q-codes, etiquette, or regional rules...")
        self.user_input.config(fg=self.COLORS["input_hint"])

    def _clear_placeholder(self, event=None):
        if not self.has_placeholder:
            return
        self.has_placeholder = False
        self.user_input.delete(0, tk.END)
        self.user_input.config(fg=self.COLORS["text"])

    def _configure_chat_tags(self):
        self.chat_area.tag_configure("meta", foreground=self.COLORS["muted"], font=("Segoe UI", 9))
        self.chat_area.tag_configure("user_name", foreground="#98b6ff", font=("Segoe UI Semibold", 10))
        self.chat_area.tag_configure("bot_name", foreground="#8ce4b5", font=("Segoe UI Semibold", 10))
        self.chat_area.tag_configure("msg", foreground=self.COLORS["text"], font=("Segoe UI", 11), lmargin1=10, lmargin2=10)
        self.chat_area.tag_configure("separator", foreground="#33435a", font=("Consolas", 8))

    def _refresh_ai_status(self):
        has_cloud = has_gemini_api_key()
        has_local = is_ollama_available()
        if has_local and has_cloud:
            self.status_badge.config(text="AI HYBRID", bg="#1f2d27", fg=self.COLORS["success"])
        elif has_local:
            self.status_badge.config(text="AI LOCAL", bg="#24303f", fg=self.COLORS["success"])
        elif has_cloud:
            self.status_badge.config(text="AI CLOUD", bg="#1f2d27", fg=self.COLORS["success"])
        else:
            self.status_badge.config(text="AI OFF", bg="#2a2230", fg=self.COLORS["warning"])

    def _send_quick_prompt(self, prompt):
        self.user_input.delete(0, tk.END)
        self.user_input.insert(0, prompt)
        self.send_message()

    def _set_input_enabled(self, enabled):
        state = tk.NORMAL if enabled else tk.DISABLED
        self.user_input.config(state=state)
        self.send_button.config(state=state)
        self.save_qso_button.config(state=state)
        self.settings_button.config(state=state)
        self.save_library_check.config(state=state)
        for button in self.quick_action_buttons:
            button.config(state=state)
        if enabled:
            if not self.user_input.get().strip():
                self._apply_placeholder()
            self.user_input.focus_set()

    def save_last_exchange(self):
        if not self.last_user_message or not self.last_bot_message:
            messagebox.showwarning("QSO Logbook", "No exchange available yet.")
            return

        add_exchange_entry(self.last_user_message, self.last_bot_message)
        messagebox.showinfo("QSO Logbook", "Saved last exchange to qso_logbook.json")

    def open_qso_logbook_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("QSO Logbook")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("900x620")
        dialog.minsize(760, 520)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)

        self._dialog_header(
            outer,
            "QSO Logbook",
            "Capture contacts, filter history, and import/export backups.",
        )

        form = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        form.pack(fill=tk.X)

        callsign_var = tk.StringVar(value="")
        band_var = tk.StringVar(value="20m")
        mode_var = tk.StringVar(value="SSB")
        report_var = tk.StringVar(value="59")

        for label, var in [
            ("Callsign", callsign_var),
            ("Band", band_var),
            ("Mode", mode_var),
            ("Signal Report", report_var),
        ]:
            cell = tk.Frame(form, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 2), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(
                cell,
                textvariable=var,
                font=("Segoe UI", 10),
                bg=self.COLORS["input"],
                fg=self.COLORS["text"],
                insertbackground=self.COLORS["text"],
                relief=tk.FLAT,
                bd=0,
            ).pack(fill=tk.X, ipady=6)

        tk.Label(outer, text="Notes", bg=self.COLORS["surface"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 2))
        notes_text = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            height=4,
            font=("Segoe UI", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        notes_text.pack(fill=tk.X)

        filters = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        filters.pack(fill=tk.X, pady=(8, 6))

        filter_callsign = tk.StringVar(value="")
        filter_band = tk.StringVar(value="")
        filter_date = tk.StringVar(value="")

        for label, var in [
            ("Filter Callsign", filter_callsign),
            ("Filter Band", filter_band),
            ("Filter Date (YYYY-MM-DD)", filter_date),
        ]:
            cell = tk.Frame(filters, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 2), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(
                cell,
                textvariable=var,
                font=("Segoe UI", 10),
                bg=self.COLORS["input"],
                fg=self.COLORS["text"],
                insertbackground=self.COLORS["text"],
                relief=tk.FLAT,
                bd=0,
            ).pack(fill=tk.X, ipady=6)

        actions = tk.Frame(outer, bg=self.COLORS["surface"])
        actions.pack(fill=tk.X, pady=(2, 10))

        history = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        history.pack(fill=tk.BOTH, expand=True)

        def refresh_logbook():
            entries = list_qso_entries()
            entries = filter_qso_entries(
                entries,
                callsign=filter_callsign.get(),
                band=filter_band.get(),
                date_prefix=filter_date.get(),
            )
            history.config(state=tk.NORMAL)
            history.delete("1.0", tk.END)
            if not entries:
                history.insert(tk.END, "No logbook entries found for current filters.")
            for entry in reversed(entries):
                history.insert(
                    tk.END,
                    f"{entry.get('utc_time', '')} | {entry.get('callsign', 'UNKNOWN')} | "
                    f"{entry.get('band', '')} | {entry.get('mode', '')} | "
                    f"RST {entry.get('signal_report', '')}\n",
                )
                if entry.get("notes"):
                    history.insert(tk.END, f"{entry.get('notes')}\n")
                history.insert(tk.END, "-" * 72 + "\n")
            history.config(state=tk.DISABLED)

        def save_manual_qso():
            add_qso_entry(
                callsign=callsign_var.get(),
                band=band_var.get(),
                mode=mode_var.get(),
                signal_report=report_var.get(),
                notes=notes_text.get("1.0", tk.END).strip(),
            )
            notes_text.delete("1.0", tk.END)
            refresh_logbook()
            messagebox.showinfo("QSO Logbook", "QSO entry saved.")

        def export_entries():
            path = filedialog.asksaveasfilename(
                title="Export QSO logbook",
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if not path:
                return

            count = export_logbook(path)
            messagebox.showinfo("QSO Logbook", f"Exported {count} entries.")

        def import_entries():
            path = filedialog.askopenfilename(
                title="Import QSO logbook",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if not path:
                return

            merge = messagebox.askyesno("Import Mode", "Merge with existing entries? Choose No to replace.")
            try:
                imported_count = import_logbook(path, merge=merge)
            except Exception as exc:
                messagebox.showerror("QSO Logbook", f"Import failed: {exc}")
                return

            refresh_logbook()
            messagebox.showinfo("QSO Logbook", f"Imported {imported_count} entries.")

        tk.Button(
            actions,
            text="Save QSO Entry",
            command=save_manual_qso,
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT)

        tk.Button(
            actions,
            text="Refresh",
            command=refresh_logbook,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        tk.Button(
            actions,
            text="Export",
            command=export_entries,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        tk.Button(
            actions,
            text="Import",
            command=import_entries,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        tk.Button(
            actions,
            text="Clear Filters",
            command=lambda: [filter_callsign.set(""), filter_band.set(""), filter_date.set(""), refresh_logbook()],
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        refresh_logbook()

    def open_ops_toolkit_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Operations Toolkit")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("560x430")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        self._dialog_header(
            outer,
            "Operations Toolkit",
            "Ham-radio focused tools for net control, repeaters, propagation, contesting, and QSL awards.",
        )

        card = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        card.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        buttons = [
            ("Net Control Mode", self.open_net_control_dialog),
            ("Repeater Directory", self.open_repeater_directory_dialog),
            ("Propagation and Grayline", self.open_propagation_dialog),
            ("Contest Assistant", self.open_contest_assistant_dialog),
            ("QSL and Awards", self.open_qsl_awards_dialog),
        ]

        for text, handler in buttons:
            btn = tk.Button(
                card,
                text=text,
                command=handler,
                bg="#2a3448",
                fg=self.COLORS["text"],
                activebackground="#36415a",
                activeforeground=self.COLORS["text"],
                relief=tk.FLAT,
                bd=0,
                font=("Segoe UI Semibold", 10),
                padx=12,
                pady=10,
                cursor="hand2",
            )
            btn.pack(fill=tk.X, padx=12, pady=(12, 0))
            self._attach_hover_effect(btn, "#2a3448", "#3a4a66")

    def open_net_control_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Net Control Mode")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("900x620")
        dialog.minsize(760, 520)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        self._dialog_header(outer, "Net Control", "Run a local net, track check-ins, and export a session log.")

        form = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        form.pack(fill=tk.X)

        net_name = tk.StringVar(value="Evening Net")
        net_freq = tk.StringVar(value="145.500 MHz")
        net_mode = tk.StringVar(value="FM")
        active_session = tk.StringVar(value="1")
        checkin_call = tk.StringVar(value="")
        checkin_note = tk.StringVar(value="")
        status_value = tk.StringVar(value="handled")

        for label, var in [
            ("Net Name", net_name),
            ("Frequency", net_freq),
            ("Mode", net_mode),
        ]:
            cell = tk.Frame(form, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 4), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        actions = tk.Frame(outer, bg=self.COLORS["surface"])
        actions.pack(fill=tk.X, pady=(10, 8))

        output = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        output.pack(fill=tk.BOTH, expand=True)

        def refresh():
            sessions = list_net_sessions()
            output.config(state=tk.NORMAL)
            output.delete("1.0", tk.END)
            if not sessions:
                output.insert(tk.END, "No net sessions yet.")
            for session in reversed(sessions):
                output.insert(
                    tk.END,
                    f"Session {session.get('id')} | {session.get('net_name')} | {session.get('frequency')} | {session.get('mode')} | Active={session.get('active')}\n",
                )
                for checkin in session.get("checkins", []):
                    output.insert(
                        tk.END,
                        f"  - {checkin.get('utc_time')} | {checkin.get('callsign')} | {checkin.get('status')} | {checkin.get('notes')}\n",
                    )
                output.insert(tk.END, "-" * 80 + "\n")
            output.config(state=tk.DISABLED)

        def create_session_action():
            session = create_net_session(net_name.get(), net_freq.get(), net_mode.get())
            active_session.set(session.get("id", "1"))
            refresh()

        def add_checkin_action():
            try:
                add_net_checkin(active_session.get(), checkin_call.get(), checkin_note.get())
            except Exception as exc:
                messagebox.showerror("Net Control", str(exc))
                return
            checkin_call.set("")
            checkin_note.set("")
            refresh()

        def update_status_action():
            try:
                update_checkin_status(active_session.get(), checkin_call.get(), status_value.get())
            except Exception as exc:
                messagebox.showerror("Net Control", str(exc))
                return
            refresh()

        def close_session_action():
            try:
                close_net_session(active_session.get())
            except Exception as exc:
                messagebox.showerror("Net Control", str(exc))
                return
            refresh()

        def export_session_action():
            path = filedialog.asksaveasfilename(
                title="Export net session",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if not path:
                return
            try:
                export_net_session_text(active_session.get(), path)
            except Exception as exc:
                messagebox.showerror("Net Control", str(exc))
                return
            messagebox.showinfo("Net Control", "Session exported successfully.")

        row2 = tk.Frame(outer, bg=self.COLORS["surface"])
        row2.pack(fill=tk.X, pady=(8, 8))
        for label, var in [
            ("Session ID", active_session),
            ("Check-in Callsign", checkin_call),
            ("Check-in Notes", checkin_note),
            ("Status", status_value),
        ]:
            cell = tk.Frame(row2, bg=self.COLORS["surface"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
            tk.Label(cell, text=label, bg=self.COLORS["surface"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        for text, cmd in [
            ("Create Session", create_session_action),
            ("Add Check-in", add_checkin_action),
            ("Update Status", update_status_action),
            ("Close Session", close_session_action),
            ("Export", export_session_action),
            ("Refresh", refresh),
        ]:
            btn = tk.Button(actions, text=text, command=cmd, bg="#2a3448", fg=self.COLORS["text"], activebackground="#36415a", activeforeground=self.COLORS["text"], relief=tk.FLAT, bd=0, font=("Segoe UI Semibold", 10), padx=12, pady=7, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self._attach_hover_effect(btn, "#2a3448", "#3a4a66")

        refresh()

    def open_repeater_directory_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Repeater Directory")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("900x600")
        dialog.minsize(760, 520)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        self._dialog_header(outer, "Repeater Directory", "Store local repeaters and generate quick memory cards.")

        name = tk.StringVar(value="")
        freq = tk.StringVar(value="")
        offset = tk.StringVar(value="")
        tone = tk.StringVar(value="")
        location = tk.StringVar(value="")
        notes = tk.StringVar(value="")
        query = tk.StringVar(value="")
        where = tk.StringVar(value="")

        form = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        form.pack(fill=tk.X)

        for label, var in [
            ("Name", name),
            ("Frequency", freq),
            ("Offset", offset),
            ("Tone", tone),
            ("Location", location),
            ("Notes", notes),
        ]:
            cell = tk.Frame(form, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 2), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        filter_row = tk.Frame(outer, bg=self.COLORS["surface"])
        filter_row.pack(fill=tk.X, pady=(10, 8))
        for label, var in [("Search", query), ("Location Filter", where)]:
            cell = tk.Frame(filter_row, bg=self.COLORS["surface"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
            tk.Label(cell, text=label, bg=self.COLORS["surface"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        actions = tk.Frame(outer, bg=self.COLORS["surface"])
        actions.pack(fill=tk.X, pady=(0, 8))

        output = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        output.pack(fill=tk.BOTH, expand=True)

        def refresh():
            entries = filter_repeaters(query=query.get(), location=where.get())
            output.config(state=tk.NORMAL)
            output.delete("1.0", tk.END)
            if not entries:
                output.insert(tk.END, "No repeaters found for current filters.")
            for entry in entries:
                output.insert(tk.END, build_memory_card(entry) + "\n")
                if entry.get("notes"):
                    output.insert(tk.END, f"  Notes: {entry.get('notes')}\n")
                output.insert(tk.END, "-" * 80 + "\n")
            output.config(state=tk.DISABLED)

        def add_action():
            add_repeater(name.get(), freq.get(), offset.get(), tone.get(), location.get(), notes.get())
            for var in [name, freq, offset, tone, location, notes]:
                var.set("")
            refresh()

        for text, cmd in [("Add Repeater", add_action), ("Refresh", refresh)]:
            btn = tk.Button(actions, text=text, command=cmd, bg="#2a3448", fg=self.COLORS["text"], activebackground="#36415a", activeforeground=self.COLORS["text"], relief=tk.FLAT, bd=0, font=("Segoe UI Semibold", 10), padx=12, pady=7, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self._attach_hover_effect(btn, "#2a3448", "#3a4a66")

        refresh()

    def open_propagation_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Propagation and Grayline")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("760x520")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        self._dialog_header(outer, "Propagation and Grayline", "Estimate useful bands and approximate sunrise/sunset UTC windows.")

        goal = tk.StringVar(value="dx")
        flux = tk.StringVar(value="120")
        kp = tk.StringVar(value="2")
        hour = tk.StringVar(value=str(datetime.utcnow().hour))
        lat = tk.StringVar(value="20.6")

        row = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        row.pack(fill=tk.X)

        for label, var in [
            ("Goal (dx/local/general)", goal),
            ("Solar Flux", flux),
            ("Kp Index", kp),
            ("UTC Hour", hour),
            ("Latitude", lat),
        ]:
            cell = tk.Frame(row, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 2), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        output = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        output.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        def calculate_action():
            try:
                rec = recommend_bands(goal=goal.get(), solar_flux=float(flux.get()), kp_index=float(kp.get()), utc_hour=int(hour.get()))
                gray = estimate_grayline_utc(float(lat.get()))
            except Exception as exc:
                messagebox.showerror("Propagation", f"Invalid inputs: {exc}")
                return

            output.config(state=tk.NORMAL)
            output.delete("1.0", tk.END)
            output.insert(tk.END, f"Band recommendation ({rec.get('goal')}): {', '.join(rec.get('bands', []))}\n")
            output.insert(tk.END, f"Reason: {rec.get('summary')}\n\n")
            output.insert(tk.END, "Grayline estimate:\n")
            output.insert(tk.END, f"Sunrise UTC: {gray.get('sunrise_utc')}\n")
            output.insert(tk.END, f"Sunset UTC: {gray.get('sunset_utc')}\n")
            output.insert(tk.END, f"Note: {gray.get('note')}\n")
            output.config(state=tk.DISABLED)

        btn = tk.Button(
            outer,
            text="Calculate",
            command=calculate_action,
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        )
        btn.pack(anchor="w", pady=(10, 0))
        self._attach_hover_effect(btn, self.COLORS["primary"], self.COLORS["primary_hover"])

        calculate_action()

    def open_contest_assistant_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Contest Assistant")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("920x620")
        dialog.minsize(760, 520)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        self._dialog_header(outer, "Contest Assistant", "Track serials, avoid dupes, and monitor QSO rate.")

        contest_name = tk.StringVar(value="")
        my_call = tk.StringVar(value="")
        exchange = tk.StringVar(value="59")
        session_id = tk.StringVar(value="1")
        their_call = tk.StringVar(value="")
        band = tk.StringVar(value="20m")
        mode = tk.StringVar(value="SSB")
        rst_recv = tk.StringVar(value="59")

        create_row = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        create_row.pack(fill=tk.X)
        for label, var in [("Contest", contest_name), ("My Callsign", my_call), ("Exchange", exchange)]:
            cell = tk.Frame(create_row, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 2), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        contact_row = tk.Frame(outer, bg=self.COLORS["surface"])
        contact_row.pack(fill=tk.X, pady=(10, 8))
        for label, var in [
            ("Session ID", session_id),
            ("Callsign", their_call),
            ("Band", band),
            ("Mode", mode),
            ("RST Recv", rst_recv),
        ]:
            cell = tk.Frame(contact_row, bg=self.COLORS["surface"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
            tk.Label(cell, text=label, bg=self.COLORS["surface"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        actions = tk.Frame(outer, bg=self.COLORS["surface"])
        actions.pack(fill=tk.X, pady=(0, 8))

        output = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        output.pack(fill=tk.BOTH, expand=True)

        def refresh():
            sessions = list_contest_sessions()
            output.config(state=tk.NORMAL)
            output.delete("1.0", tk.END)
            if not sessions:
                output.insert(tk.END, "No contest sessions yet.")
            for s in reversed(sessions):
                rate = estimate_qso_rate_per_hour(s.get("id"))
                output.insert(tk.END, f"Session {s.get('id')} | {s.get('contest_name')} | Serial {s.get('serial')} | Rate {rate}/hr\n")
                for c in s.get("contacts", []):
                    output.insert(tk.END, f"  - {c.get('utc_time')} | {c.get('callsign')} | {c.get('band')} {c.get('mode')} | Sent {c.get('exchange_sent')}\n")
                output.insert(tk.END, "-" * 80 + "\n")
            output.config(state=tk.DISABLED)

        def create_action():
            session = create_contest_session(contest_name.get(), my_call.get(), exchange.get())
            session_id.set(session.get("id", "1"))
            refresh()

        def log_action():
            dup = is_duplicate_callsign(session_id.get(), their_call.get())
            if dup and not messagebox.askyesno("Contest Assistant", "Duplicate callsign detected. Log anyway?"):
                return
            try:
                log_contest_contact(session_id.get(), their_call.get(), band.get(), mode.get(), rst_recv.get())
            except Exception as exc:
                messagebox.showerror("Contest Assistant", str(exc))
                return
            their_call.set("")
            refresh()

        for text, cmd in [("Create Session", create_action), ("Log Contact", log_action), ("Refresh", refresh)]:
            btn = tk.Button(actions, text=text, command=cmd, bg="#2a3448", fg=self.COLORS["text"], activebackground="#36415a", activeforeground=self.COLORS["text"], relief=tk.FLAT, bd=0, font=("Segoe UI Semibold", 10), padx=12, pady=7, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self._attach_hover_effect(btn, "#2a3448", "#3a4a66")

        refresh()

    def open_qsl_awards_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("QSL and Awards")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("920x620")
        dialog.minsize(760, 520)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        self._dialog_header(outer, "QSL and Awards", "Track QSL status and see DXCC/WAS-style progress.")

        callsign = tk.StringVar(value="")
        country = tk.StringVar(value="")
        us_state = tk.StringVar(value="")
        band = tk.StringVar(value="20m")
        mode = tk.StringVar(value="SSB")
        qsl_sent = tk.BooleanVar(value=False)
        qsl_recv = tk.BooleanVar(value=False)
        mark_call = tk.StringVar(value="")

        form = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        form.pack(fill=tk.X)
        for label, var in [
            ("Callsign", callsign),
            ("Country", country),
            ("US State", us_state),
            ("Band", band),
            ("Mode", mode),
        ]:
            cell = tk.Frame(form, bg=self.COLORS["panel"])
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 2), pady=10)
            tk.Label(cell, text=label, bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w")
            tk.Entry(cell, textvariable=var, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(fill=tk.X, ipady=6)

        flags = tk.Frame(outer, bg=self.COLORS["surface"])
        flags.pack(fill=tk.X, pady=(8, 6))
        tk.Checkbutton(flags, text="QSL Sent", variable=qsl_sent, bg=self.COLORS["surface"], fg=self.COLORS["muted"], activebackground=self.COLORS["surface"], activeforeground=self.COLORS["text"], selectcolor=self.COLORS["surface"], font=("Segoe UI", 9)).pack(side=tk.LEFT)
        tk.Checkbutton(flags, text="QSL Received", variable=qsl_recv, bg=self.COLORS["surface"], fg=self.COLORS["muted"], activebackground=self.COLORS["surface"], activeforeground=self.COLORS["text"], selectcolor=self.COLORS["surface"], font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(12, 0))

        marker = tk.Frame(outer, bg=self.COLORS["surface"])
        marker.pack(fill=tk.X, pady=(0, 8))
        tk.Label(marker, text="Mark Callsign", bg=self.COLORS["surface"], fg=self.COLORS["muted"], font=("Segoe UI", 9)).pack(side=tk.LEFT)
        tk.Entry(marker, textvariable=mark_call, font=("Segoe UI", 10), bg=self.COLORS["input"], fg=self.COLORS["text"], insertbackground=self.COLORS["text"], relief=tk.FLAT, bd=0).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8), ipady=6)

        actions = tk.Frame(outer, bg=self.COLORS["surface"])
        actions.pack(fill=tk.X, pady=(0, 8))

        output = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        output.pack(fill=tk.BOTH, expand=True)

        def refresh():
            records = list_qsl_records()
            stats = award_progress()
            output.config(state=tk.NORMAL)
            output.delete("1.0", tk.END)
            output.insert(
                tk.END,
                f"Confirmed: {stats.get('confirmed_qsls')} | DXCC entities: {stats.get('dxcc_entities_confirmed')} ({stats.get('dxcc_progress_percent')}%) | "
                f"WAS states: {stats.get('was_states_confirmed')} ({stats.get('was_progress_percent')}%)\n",
            )
            output.insert(tk.END, "-" * 80 + "\n")
            if not records:
                output.insert(tk.END, "No QSL records yet.")
            for record in records:
                output.insert(
                    tk.END,
                    f"{record.get('callsign')} | {record.get('country')} | {record.get('us_state')} | {record.get('band')} {record.get('mode')} | "
                    f"Sent={record.get('qsl_sent')} Recv={record.get('qsl_received')}\n",
                )
            output.config(state=tk.DISABLED)

        def add_action():
            try:
                add_qsl_record(
                    callsign.get(),
                    country.get(),
                    us_state.get(),
                    band.get(),
                    mode.get(),
                    qsl_sent.get(),
                    qsl_recv.get(),
                )
            except Exception as exc:
                messagebox.showerror("QSL and Awards", str(exc))
                return
            callsign.set("")
            refresh()

        def mark_action():
            updated = mark_qsl_status(mark_call.get(), sent=qsl_sent.get(), received=qsl_recv.get())
            if updated == 0:
                messagebox.showwarning("QSL and Awards", "No matching callsign found.")
            refresh()

        for text, cmd in [
            ("Add Record", add_action),
            ("Mark Status", mark_action),
            ("Refresh", refresh),
        ]:
            btn = tk.Button(actions, text=text, command=cmd, bg="#2a3448", fg=self.COLORS["text"], activebackground="#36415a", activeforeground=self.COLORS["text"], relief=tk.FLAT, bd=0, font=("Segoe UI Semibold", 10), padx=12, pady=7, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self._attach_hover_effect(btn, "#2a3448", "#3a4a66")

        refresh()

    def open_settings_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Gemini Settings")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("560x320")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        container = tk.Frame(dialog, bg=self.COLORS["surface"])
        container.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        self._dialog_header(
            container,
            "Gemini Settings",
            "Optional cloud assistant fallback. Values are stored in your local .env file.",
        )

        tk.Label(
            container,
            text="Gemini API Key",
            bg=self.COLORS["surface"],
            fg=self.COLORS["text"],
            font=("Segoe UI", 11)
        ).pack(anchor="w")

        api_key_var = tk.StringVar(value=os.getenv("GEMINI_API_KEY", ""))
        api_key_entry = tk.Entry(
            container,
            textvariable=api_key_var,
            show="*",
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI", 11)
        )
        api_key_entry.pack(fill=tk.X, pady=(4, 12))

        show_key_var = tk.BooleanVar(value=False)

        def toggle_key_visibility():
            api_key_entry.config(show="" if show_key_var.get() else "*")

        tk.Checkbutton(
            container,
            text="Show API key",
            variable=show_key_var,
            command=toggle_key_visibility,
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            activebackground=self.COLORS["surface"],
            activeforeground=self.COLORS["text"],
            selectcolor=self.COLORS["surface"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 10))

        tk.Label(
            container,
            text="Gemini Model",
            bg=self.COLORS["surface"],
            fg=self.COLORS["text"],
            font=("Segoe UI", 11)
        ).pack(anchor="w")

        model_var = tk.StringVar(value=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
        model_entry = tk.Entry(
            container,
            textvariable=model_var,
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI", 11)
        )
        model_entry.pack(fill=tk.X, pady=(4, 14))

        tk.Label(
            container,
            text="Example model: gemini-2.5-flash",
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 10))

        actions = tk.Frame(container, bg=self.COLORS["surface"])
        actions.pack(fill=tk.X)

        def on_save():
            save_gemini_settings(api_key_var.get(), model_var.get())
            self._refresh_ai_status()
            if has_gemini_api_key():
                self.add_message("Bot", "Gemini settings saved. AI mode is active.")
            else:
                self.add_message("Bot", "Gemini key cleared. Running in local-only mode.")
            messagebox.showinfo("Saved", "Settings saved to .env")
            dialog.destroy()

        save_button = tk.Button(
            actions,
            text="Save",
            command=on_save,
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        save_button.pack(side=tk.RIGHT)

        cancel_button = tk.Button(
            actions,
            text="Cancel",
            command=dialog.destroy,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        cancel_button.pack(side=tk.RIGHT, padx=(0, 8))

        api_key_entry.focus_set()

    def open_morse_audio_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Morse and Audio Tools")
        dialog.configure(bg=self.COLORS["surface"])
        dialog.geometry("860x700")
        dialog.minsize(720, 620)
        dialog.transient(self.root)
        dialog.grab_set()

        outer = tk.Frame(dialog, bg=self.COLORS["surface"])
        outer.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)

        self._dialog_header(
            outer,
            "Morse and Audio Tools",
            "Convert text and Morse, generate speech, and transcribe WAV audio.",
        )

        morse_label = tk.Label(
            outer,
            text="Morse Code (Local)",
            bg=self.COLORS["surface"],
            fg=self.COLORS["text"],
            font=("Segoe UI Semibold", 12),
        )
        morse_label.pack(anchor="w")

        top = tk.Frame(outer, bg=self.COLORS["panel"], highlightthickness=1, highlightbackground="#2b3648")
        top.pack(fill=tk.BOTH, expand=True, pady=(8, 12))

        left = tk.Frame(top, bg=self.COLORS["panel"])
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 4), pady=10)
        right = tk.Frame(top, bg=self.COLORS["panel"])
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 10), pady=10)

        tk.Label(left, text="Plain text", bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 10)).pack(anchor="w")
        text_input = scrolledtext.ScrolledText(
            left,
            wrap=tk.WORD,
            height=8,
            font=("Segoe UI", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        text_input.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        tk.Label(right, text="Morse code", bg=self.COLORS["panel"], fg=self.COLORS["muted"], font=("Segoe UI", 10)).pack(anchor="w")
        morse_input = scrolledtext.ScrolledText(
            right,
            wrap=tk.WORD,
            height=8,
            font=("Consolas", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        morse_input.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        morse_actions = tk.Frame(outer, bg=self.COLORS["surface"])
        morse_actions.pack(fill=tk.X, pady=(0, 14))

        def encode_to_morse():
            src = text_input.get("1.0", tk.END).strip()
            out = text_to_morse(src)
            morse_input.delete("1.0", tk.END)
            morse_input.insert("1.0", out)

        def decode_from_morse():
            src = morse_input.get("1.0", tk.END).strip()
            out = morse_to_text(src)
            text_input.delete("1.0", tk.END)
            text_input.insert("1.0", out)

        tk.Button(
            morse_actions,
            text="Encode Text -> Morse",
            command=encode_to_morse,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT)

        tk.Button(
            morse_actions,
            text="Decode Morse -> Text",
            command=decode_from_morse,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        sep = tk.Frame(outer, height=1, bg="#2b3546")
        sep.pack(fill=tk.X, pady=(2, 12))

        audio_title = tk.Label(
            outer,
            text="Audio <-> Text (Local)",
            bg=self.COLORS["surface"],
            fg=self.COLORS["text"],
            font=("Segoe UI Semibold", 12),
        )
        audio_title.pack(anchor="w")

        tk.Label(
            outer,
            text="Text to audio (WAV)",
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(8, 2))

        tts_text = tk.Entry(
            outer,
            font=("Segoe UI", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
        )
        tts_text.pack(fill=tk.X, ipady=7)

        tts_row = tk.Frame(outer, bg=self.COLORS["surface"])
        tts_row.pack(fill=tk.X, pady=(8, 10))

        tts_out = tk.StringVar(value="output.wav")
        tts_out_entry = tk.Entry(
            tts_row,
            textvariable=tts_out,
            font=("Segoe UI", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
        )
        tts_out_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7)

        def browse_tts_output():
            path = filedialog.asksaveasfilename(
                title="Save WAV file",
                defaultextension=".wav",
                filetypes=[("WAV files", "*.wav"), ("All files", "*.*")],
            )
            if path:
                tts_out.set(path)

        tk.Button(
            tts_row,
            text="Browse",
            command=browse_tts_output,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        def run_tts():
            ok, result = text_to_speech_wav(tts_text.get(), tts_out.get())
            if ok:
                messagebox.showinfo("Success", result)
            else:
                messagebox.showerror("TTS Error", result)

        tk.Button(
            outer,
            text="Generate Speech",
            command=run_tts,
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(anchor="w", pady=(0, 12))

        tk.Label(
            outer,
            text="Audio to text (WAV, mono 16-bit PCM)",
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 10),
        ).pack(anchor="w")

        stt_row = tk.Frame(outer, bg=self.COLORS["surface"])
        stt_row.pack(fill=tk.X, pady=(6, 8))

        stt_in = tk.StringVar(value="")
        stt_in_entry = tk.Entry(
            stt_row,
            textvariable=stt_in,
            font=("Segoe UI", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
        )
        stt_in_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7)

        dnd_enabled = self._enable_optional_wav_drop(stt_in_entry, stt_in)

        def browse_stt_input():
            path = filedialog.askopenfilename(
                title="Select WAV file",
                filetypes=[("WAV files", "*.wav"), ("All files", "*.*")],
            )
            if path:
                stt_in.set(path)

        tk.Button(
            stt_row,
            text="Browse",
            command=browse_stt_input,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        tk.Label(
            outer,
            text=(
                "Tip: drag and drop WAV into the input field."
                if dnd_enabled
                else "Tip: drag/drop requires tkinterdnd2. You can still browse for WAV files."
            ),
            bg=self.COLORS["surface"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 4))

        stt_output = scrolledtext.ScrolledText(
            outer,
            wrap=tk.WORD,
            height=4,
            font=("Segoe UI", 10),
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=8,
        )
        stt_output.pack(fill=tk.BOTH, expand=True, pady=(2, 8))

        def run_stt():
            ok, result = audio_to_text_wav(stt_in.get())
            stt_output.delete("1.0", tk.END)
            stt_output.insert("1.0", result)

            warning = analyze_wav_noise_warning(stt_in.get())
            if warning:
                stt_output.insert(tk.END, f"\n\nAudio warning: {warning}")

            if not ok:
                messagebox.showwarning("Audio to Text", result)
            elif warning:
                messagebox.showwarning("Audio Quality", warning)

        def export_transcript():
            content = stt_output.get("1.0", tk.END).strip()
            if not content:
                messagebox.showwarning("Export Transcript", "No transcript to export.")
                return

            path = filedialog.asksaveasfilename(
                title="Save transcript",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if not path:
                return

            with open(path, "w", encoding="utf-8") as file:
                file.write(content)
            messagebox.showinfo("Export Transcript", f"Transcript saved to: {path}")

        tk.Button(
            outer,
            text="Transcribe Audio",
            command=run_stt,
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(anchor="w")

        tk.Button(
            outer,
            text="Export Transcript",
            command=export_transcript,
            bg="#2a3448",
            fg=self.COLORS["text"],
            activebackground="#36415a",
            activeforeground=self.COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            font=("Segoe UI Semibold", 10),
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(anchor="w", pady=(8, 0))

    def _enable_optional_wav_drop(self, widget, value_var):
        try:
            tkdnd = importlib.import_module("tkinterdnd2")
            dnd_files = tkdnd.DND_FILES
        except Exception:
            return False

        def on_drop(event):
            raw = (event.data or "").strip()
            if raw.startswith("{") and raw.endswith("}"):
                raw = raw[1:-1]
            value_var.set(raw)

        try:
            widget.drop_target_register(dnd_files)
            widget.dnd_bind("<<Drop>>", on_drop)
            return True
        except Exception:
            return False

    def add_message(self, sender, message):
        stamp = datetime.now().strftime("%H:%M")
        sender_tag = "user_name" if sender.lower() == "you" else "bot_name"

        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, "-" * 56 + "\n", "separator")
        self.chat_area.insert(tk.END, f"{sender}", sender_tag)
        self.chat_area.insert(tk.END, f"   {stamp}\n", "meta")
        self.chat_area.insert(tk.END, f"{message}\n\n", "msg")
        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.yview(tk.END)

    def send_message(self, event=None):
        self._clear_placeholder()
        query = self.user_input.get().strip()
        if not query:
            return

        self.last_user_message = query
        self.add_message("You", query)
        self.user_input.delete(0, tk.END)
        self._set_input_enabled(False)
        self._start_status_animation("Generating response")

        threading.Thread(target=self._process_query, args=(query,), daemon=True).start()

    def _process_query(self, query):
        try:
            response = handle_query(query)
        except Exception:
            response = "Something went wrong while generating a response. Please try again."

        self.root.after(0, lambda: self._finish_response(response))

    def _finish_response(self, response):
        self.last_bot_message = response
        self.add_message("Bot", response)
        self._set_input_enabled(True)
        self._stop_status_animation()
        counts = get_api_usage()
        self._set_footer_status(
            f"Ready | Local LLM: {counts.get('local_llm', 0)} | Gemini: {counts.get('gemini', 0)}"
        )


if __name__ == "__main__":
    root = create_root_window()
    app = ChatbotGUI(root)
    root.mainloop()