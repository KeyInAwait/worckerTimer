import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
from timer.timer_core import FocusTimerCore
from system_manager import SystemManager


class FocusWidgetWindow:
    """Кроссплатформенный всплывающий виджет с поддержкой 4K HiDPI и сглаживанием."""

    BG_MAIN = "#181825"
    BG_CARD = "#1e1e2e"
    BG_INPUT = "#2a2b3d"
    BG_HOVER = "#45475a"
    TEXT_PRIMARY = "#cdd6f4"
    TEXT_MUTED = "#a6adc8"

    COLOR_IDLE = "#89b4fa"
    COLOR_RUNNING = "#f38ba8"
    COLOR_PAUSED = "#f9e2af"
    COLOR_RING_BG = "#313244"

    def __init__(
        self,
        root: tk.Tk,
        timer_core: FocusTimerCore,
        system_manager: SystemManager,
        on_quit_app,
    ):
        self.root = root
        self.core = timer_core
        self.sys = system_manager
        self.on_quit_app = on_quit_app

        self.font_family = self.sys.get_ui_font_family()
        self.anchor = self.sys.get_widget_anchor()

        # Синхронизируем внутренний масштаб Tk с реальным DPI 4K-монитора
        self.dpi_scale = self.root.winfo_fpixels("1i") / 96.0
        try:
            self.root.tk.call("tk", "scaling", self.dpi_scale * (96.0 / 72.0))
        except tk.TclError:
            pass

        self.width = int(310 * self.dpi_scale)
        self.height = int(420 * self.dpi_scale)
        self.is_visible = False
        self.in_settings = False
        self._ring_photo = None  # Ссылка на картинку кольца, чтобы не удалил сборщик мусора

        self._setup_window()
        self._build_ui()

    def _s(self, val: int) -> int:
        return max(1, int(val * self.dpi_scale))

    def _setup_window(self):
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        try:
            self.root.attributes("-alpha", 0.97)
        except tk.TclError:
            pass

        self.root.configure(bg=self.BG_MAIN)
        self.root.bind("<FocusOut>", self._on_focus_out)
        self.root.withdraw()

    def _build_ui(self):
        container = tk.Frame(
            self.root, bg=self.BG_CARD, highlightbackground="#45475a", highlightthickness=1
        )
        container.pack(fill="both", expand=True, padx=1, pady=1)

        # 1. Верхняя панель
        header = tk.Frame(container, bg=self.BG_CARD)
        header.pack(fill="x", padx=self._s(16), pady=(self._s(14), self._s(6)))

        self.status_dot = tk.Label(
            header, text="●", bg=self.BG_CARD, fg=self.COLOR_IDLE, font=(self.font_family, 10)
        )
        self.status_dot.pack(side="left")

        self.status_label = tk.Label(
            header,
            text="УВЕДОМЛЕНИЯ ВКЛ",
            bg=self.BG_CARD,
            fg=self.TEXT_MUTED,
            font=(self.font_family, 8, "bold"),
        )
        self.status_label.pack(side="left", padx=(self._s(6), 0))

        hide_btn = tk.Label(
            header,
            text="✕",
            bg=self.BG_CARD,
            fg=self.TEXT_MUTED,
            font=(self.font_family, 11),
            cursor="hand2",
        )
        hide_btn.pack(side="right")
        hide_btn.bind("<Button-1>", lambda e: self.hide())
        hide_btn.bind("<Enter>", lambda e: hide_btn.config(fg=self.TEXT_PRIMARY))
        hide_btn.bind("<Leave>", lambda e: hide_btn.config(fg=self.TEXT_MUTED))

        self.gear_btn = tk.Label(
            header,
            text="⚙",
            bg=self.BG_CARD,
            fg=self.TEXT_MUTED,
            font=(self.font_family, 12),
            cursor="hand2",
            padx=self._s(6),
        )
        self.gear_btn.pack(side="right", padx=(0, self._s(6)))
        self.gear_btn.bind("<Button-1>", lambda e: self._toggle_settings_view())
        self.gear_btn.bind("<Enter>", lambda e: self.gear_btn.config(fg=self.COLOR_IDLE))
        self.gear_btn.bind(
            "<Leave>",
            lambda e: self.gear_btn.config(
                fg=self.COLOR_IDLE if self.in_settings else self.TEXT_MUTED
            ),
        )

        # Контейнер экранов
        self.body_frame = tk.Frame(container, bg=self.BG_CARD)
        self.body_frame.pack(fill="both", expand=True)

        self.timer_view = tk.Frame(self.body_frame, bg=self.BG_CARD)
        self.settings_view = tk.Frame(self.body_frame, bg=self.BG_CARD)

        self._build_timer_view(self.timer_view)
        self._build_settings_view(self.settings_view)

        self.timer_view.pack(fill="both", expand=True)

    def _build_settings_view(self, parent: tk.Frame):
        tk.Label(
            parent,
            text="НАСТРОЙКИ ВИДЖЕТА",
            bg=self.BG_CARD,
            fg=self.TEXT_PRIMARY,
            font=(self.font_family, 10, "bold"),
        ).pack(anchor="w", padx=self._s(16), pady=(self._s(10), self._s(12)))

        auto_card = tk.Frame(parent, bg=self.BG_INPUT, padx=self._s(12), pady=self._s(10))
        auto_card.pack(fill="x", padx=self._s(16), pady=(0, self._s(8)))

        tk.Label(
            auto_card,
            text="Запускать с Windows",
            bg=self.BG_INPUT,
            fg=self.TEXT_PRIMARY,
            font=(self.font_family, 9, "bold"),
        ).pack(side="left")

        is_auto = self.sys.is_autostart_enabled()
        self.autostart_toggle = tk.Button(
            auto_card,
            text="ВКЛ" if is_auto else "ВЫКЛ",
            command=self._toggle_autostart,
            bg=self.COLOR_IDLE if is_auto else self.BG_HOVER,
            fg="#11111b" if is_auto else self.TEXT_MUTED,
            relief="flat",
            font=(self.font_family, 8, "bold"),
            cursor="hand2",
            width=6,
            pady=self._s(2),
        )
        self.autostart_toggle.pack(side="right")

        sound_card = tk.Frame(parent, bg=self.BG_INPUT, padx=self._s(12), pady=self._s(10))
        sound_card.pack(fill="x", padx=self._s(16), pady=(0, self._s(16)))

        tk.Label(
            sound_card,
            text="Звук старта и финиша",
            bg=self.BG_INPUT,
            fg=self.TEXT_PRIMARY,
            font=(self.font_family, 9, "bold"),
        ).pack(side="left")

        self.sound_toggle = tk.Button(
            sound_card,
            text="ВКЛ",
            command=self._toggle_sound,
            bg=self.COLOR_IDLE,
            fg="#11111b",
            relief="flat",
            font=(self.font_family, 8, "bold"),
            cursor="hand2",
            width=6,
            pady=self._s(2),
        )
        self.sound_toggle.pack(side="right")

        back_btn = tk.Button(
            parent,
            text="← Вернуться к таймеру",
            command=self._toggle_settings_view,
            bg=self.BG_HOVER,
            fg=self.TEXT_PRIMARY,
            relief="flat",
            font=(self.font_family, 9, "bold"),
            cursor="hand2",
            pady=self._s(6),
        )
        back_btn.pack(fill="x", padx=self._s(16), pady=(0, self._s(8)))

        quit_btn = tk.Button(
            parent,
            text="Закрыть программу полностью",
            command=self.on_quit_app,
            bg=self.BG_CARD,
            fg=self.COLOR_RUNNING,
            activebackground=self.BG_INPUT,
            activeforeground=self.COLOR_RUNNING,
            relief="flat",
            font=(self.font_family, 8),
            cursor="hand2",
            pady=self._s(4),
        )
        quit_btn.pack(side="bottom", pady=(0, self._s(12)))
    def _render_smooth_ring(self, ratio: float, color: str) -> ImageTk.PhotoImage:
        """Рисует идеально гладкое кольцо прогресса с 4x-сглаживанием для 4K-экранов."""
        ss = 4  # Коэффициент суперсэмплинга
        size = self.canvas_size * ss
        pad = self._s(12) * ss
        width = self._s(8) * ss

        img = Image.new("RGBA", (size, size), self.BG_CARD)
        draw = ImageDraw.Draw(img)

        # Фоновое кольцо
        draw.ellipse((pad, pad, size - pad, size - pad), outline=self.COLOR_RING_BG, width=width)

        # Активная дуга (идет против часовой стрелки от 12 часов)
        if ratio > 0.002:
            angle = ratio * 360.0
            start_deg = -90 - angle
            end_deg = -90
            draw.arc(
                (pad, pad, size - pad, size - pad),
                start=start_deg,
                end=end_deg,
                fill=color,
                width=width,
            )

        smooth_img = img.resize((self.canvas_size, self.canvas_size), Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(smooth_img)

    def _build_timer_view(self, parent: tk.Frame):
        self.canvas_size = self._s(168)
        self.canvas = tk.Canvas(
            parent,
            width=self.canvas_size,
            height=self.canvas_size,
            bg=self.BG_CARD,
            highlightthickness=0,
        )
        self.canvas.pack(pady=(self._s(4), self._s(10)))

        self._ring_photo = self._render_smooth_ring(1.0, self.COLOR_IDLE)
        self.ring_img_id = self.canvas.create_image(
            self.canvas_size // 2, self.canvas_size // 2, image=self._ring_photo
        )

        self.time_text_id = self.canvas.create_text(
            self.canvas_size // 2,
            self.canvas_size // 2 - self._s(4),
            text="25:00",
            fill=self.TEXT_PRIMARY,
            font=(self.font_family, 23, "bold"),
        )
        self.sub_text_id = self.canvas.create_text(
            self.canvas_size // 2,
            self.canvas_size // 2 + self._s(24),
            text="готов к работе",
            fill=self.TEXT_MUTED,
            font=(self.font_family, 8),
        )

        presets_frame = tk.Frame(parent, bg=self.BG_CARD)
        presets_frame.pack(fill="x", padx=self._s(16), pady=(0, self._s(8)))

        for idx, mins in enumerate((15, 25, 45)):
            btn = self._create_flat_button(
                presets_frame, f"{mins} мин", lambda m=mins: self._apply_minutes(m)
            )
            pad_right = self._s(6) if idx < 2 else 0
            btn.pack(side="left", expand=True, fill="x", padx=(0, pad_right))

        custom_frame = tk.Frame(
            parent,
            bg=self.BG_INPUT,
            highlightbackground="#45475a",
            highlightthickness=1,
            padx=self._s(10),
            pady=self._s(6),
        )
        custom_frame.pack(fill="x", padx=self._s(16), pady=(0, self._s(12)))

        tk.Label(
            custom_frame,
            text="Своё время (мин):",
            bg=self.BG_INPUT,
            fg=self.TEXT_MUTED,
            font=(self.font_family, 9),
        ).pack(side="left")

        set_btn = tk.Button(
            custom_frame,
            text="Задать",
            command=self._apply_custom_input,
            bg=self.BG_HOVER,
            fg=self.TEXT_PRIMARY,
            activebackground=self.COLOR_IDLE,
            activeforeground="#11111b",
            relief="flat",
            font=(self.font_family, 8, "bold"),
            cursor="hand2",
            padx=self._s(8),
            pady=self._s(2),
        )
        set_btn.pack(side="right")

        self.custom_min_var = tk.StringVar(value="25")
        entry = tk.Entry(
            custom_frame,
            textvariable=self.custom_min_var,
            width=4,
            justify="center",
            bg="#181825",
            fg=self.TEXT_PRIMARY,
            insertbackground=self.COLOR_IDLE,
            highlightbackground=self.COLOR_IDLE,
            highlightthickness=1,
            relief="flat",
            font=(self.font_family, 10, "bold"),
        )
        entry.pack(side="right", padx=(self._s(6), self._s(6)), ipady=self._s(2))
        entry.bind("<Return>", lambda e: self._apply_custom_input())

        controls_frame = tk.Frame(parent, bg=self.BG_CARD)
        controls_frame.pack(fill="x", padx=self._s(16), pady=(0, self._s(14)))

        self.start_btn = tk.Button(
            controls_frame,
            text="▶ Старт",
            command=self.core.start,
            bg=self.COLOR_IDLE,
            fg="#11111b",
            activebackground="#74c7ec",
            relief="flat",
            font=(self.font_family, 9, "bold"),
            cursor="hand2",
            pady=self._s(6),
        )
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0, self._s(4)))

        self.pause_btn = tk.Button(
            controls_frame,
            text="⏸ Пауза",
            command=self.core.pause,
            bg=self.BG_INPUT,
            fg=self.TEXT_PRIMARY,
            activebackground=self.BG_HOVER,
            relief="flat",
            font=(self.font_family, 9),
            cursor="hand2",
            pady=self._s(6),
        )
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=self._s(4))

        self.stop_btn = tk.Button(
            controls_frame,
            text="⏹ Стоп",
            command=self.core.stop,
            bg=self.BG_INPUT,
            fg=self.COLOR_RUNNING,
            activebackground=self.BG_HOVER,
            relief="flat",
            font=(self.font_family, 9),
            cursor="hand2",
            pady=self._s(6),
        )
        self.stop_btn.pack(side="left", expand=True, fill="x", padx=(self._s(4), 0))

    def _create_flat_button(self, parent, text, command):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=self.BG_INPUT,
            fg=self.TEXT_PRIMARY,
            activebackground=self.BG_HOVER,
            activeforeground=self.TEXT_PRIMARY,
            relief="flat",
            font=(self.font_family, 8, "bold"),
            cursor="hand2",
            pady=self._s(4),
        )

    def _toggle_settings_view(self):
        self.in_settings = not self.in_settings
        if self.in_settings:
            self.timer_view.pack_forget()
            self.settings_view.pack(fill="both", expand=True)
            self.gear_btn.config(fg=self.COLOR_IDLE)
        else:
            self.settings_view.pack_forget()
            self.timer_view.pack(fill="both", expand=True)
            self.gear_btn.config(fg=self.TEXT_MUTED)

    def _toggle_autostart(self):
        new_state = not self.sys.is_autostart_enabled()
        actual_state = self.sys.set_autostart_enabled(new_state)
        self.autostart_toggle.config(
            text="ВКЛ" if actual_state else "ВЫКЛ",
            bg=self.COLOR_IDLE if actual_state else self.BG_HOVER,
            fg="#11111b" if actual_state else self.TEXT_MUTED,
        )

    def _toggle_sound(self):
        is_on = self.core.toggle_sound()
        self.sound_toggle.config(
            text="ВКЛ" if is_on else "ВЫКЛ",
            bg=self.COLOR_IDLE if is_on else self.BG_HOVER,
            fg="#11111b" if is_on else self.TEXT_MUTED,
        )

    def _apply_minutes(self, mins: int):
        self.custom_min_var.set(str(mins))
        self.core.set_duration(mins)

    def _apply_custom_input(self):
        try:
            mins = int(self.custom_min_var.get().strip())
            self.core.set_duration(mins)
        except ValueError:
            self.custom_min_var.set(str(self.core.total_seconds // 60))

    def update_view(self, remaining: int, total: int, state: str):
        self.root.after(0, self._render_state, remaining, total, state)

    def _render_state(self, remaining: int, total: int, state: str):
        mins, secs = divmod(remaining, 60)
        self.canvas.itemconfig(self.time_text_id, text=f"{mins:02d}:{secs:02d}")

        ratio = (remaining / total) if total > 0 else 0.0

        if state == "running":
            color = self.COLOR_RUNNING
            self.status_label.config(text="УВЕДОМЛЕНИЯ ВЫКЛ", fg=color)
            self.canvas.itemconfig(self.sub_text_id, text="режим фокуса")
            self.start_btn.config(state="disabled", bg=self.BG_INPUT, fg=self.TEXT_MUTED)
            self.pause_btn.config(state="normal")
        elif state == "paused":
            color = self.COLOR_PAUSED
            self.status_label.config(text="ПАУЗА (УВЕДОМЛ. ВКЛ)", fg=color)
            self.canvas.itemconfig(self.sub_text_id, text="на паузе")
            self.start_btn.config(state="normal", text="▶ Далее", bg=color, fg="#11111b")
            self.pause_btn.config(state="disabled")
        else:
            color = self.COLOR_IDLE
            self.status_label.config(text="УВЕДОМЛЕНИЯ ВКЛ", fg=self.TEXT_MUTED)
            self.canvas.itemconfig(self.sub_text_id, text="готов к работе")
            self.start_btn.config(state="normal", text="▶ Старт", bg=color, fg="#11111b")
            self.pause_btn.config(state="disabled")

        self.status_dot.config(fg=color)
        self._ring_photo = self._render_smooth_ring(ratio, color)
        self.canvas.itemconfig(self.ring_img_id, image=self._ring_photo)

    def toggle_visibility(self):
        if self.is_visible:
            self.hide()
        else:
            self.show()

    def show(self):
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = screen_w - self.width - self._s(16)
        y = self._s(40) if self.anchor == "top_right" else screen_h - self.height - self._s(56)

        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.is_visible = True

    def hide(self):
        if self.in_settings:
            self._toggle_settings_view()
            self.root.withdraw()
            self.is_visible = False
    def _on_focus_out(self, event):
        if self.root.focus_get() is None:
            self.hide()