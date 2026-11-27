import math
import threading
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont
import pystray

from system_manager import SystemManager
from timer.timer_core import FocusTimerCore
from UI.widget_ui import FocusWidgetWindow


class SystemTrayComponent:
    """Управление иконкой и контекстным меню в системном трее."""

    def __init__(
        self,
        root: tk.Tk,
        timer_core: FocusTimerCore,
        widget: FocusWidgetWindow,
        system_manager: SystemManager,
        on_quit_app,
    ):
        self.root = root
        self.core = timer_core
        self.widget = widget
        self.sys = system_manager
        self.on_quit_app = on_quit_app

        self.last_rendered_key = None
        self.icon = self._create_icon()

    @staticmethod
    def _load_thick_font(size: int):
        """Загружает максимально жирный шрифт для четкости на маленькой иконке 16x16."""
        for font_name in ("seguibl.ttf", "impact.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
            try:
                return ImageFont.truetype(font_name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    @classmethod
    def _generate_icon_image(cls, state: str, badge_text: str) -> Image.Image:
        """Рисует полноразмерный контрастный бейдж без рамок, чтобы цифры занимали максимум места."""
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Яркий контрастный фон под каждый статус + темный текст (читается в разы лучше светлого на темном)
        palettes = {
            "idle": ("#3b82f6", "#ffffff"),     # Насыщенный синий фон, белые цифры
            "running": ("#f43f5e", "#ffffff"),  # Яркий кораллово-красный фон, белые цифры
            "paused": ("#facc15", "#11111b"),   # Ярко-желтый фон, черные цифры
        }
        bg_color, fg_color = palettes.get(state, ("#3b82f6", "#ffffff"))

        # Заливаем весь квадрат почти без полей (только легкое скругление 10px)
        draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=12, fill=bg_color)

        # Максимально крупный размер шрифта в зависимости от количества цифр
        if len(badge_text) >= 3:
            font_size = 34
        elif len(badge_text) == 2:
            font_size = 48
        else:
            font_size = 54

        font = cls._load_thick_font(font_size)

        # Точное центрирование по реальным границам глифов
        bbox = draw.textbbox((0, 0), badge_text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        x = (size - text_w) // 2 - bbox[0]
        y = (size - text_h) // 2 - bbox[1]

        stroke_color = "#11111b" if fg_color == "#ffffff" else "#ffffff"
        draw.text(
            (x, y),
            badge_text,
            fill=fg_color,
            font=font,
            stroke_width=2,
            stroke_fill=stroke_color,
        )
        return img

    @staticmethod
    def _format_tray_badge(remaining: int, state: str) -> str:
        if state == "idle":
            return str(max(1, remaining // 60))
        # На последней минуте показываем точные секунды (59, 58, ...), до этого — минуты
        if remaining < 60:
            return f"{remaining}"
        return str(math.ceil(remaining / 60))

    def _create_icon(self) -> pystray.Icon:
        menu = pystray.Menu(
            pystray.MenuItem("Открыть / Скрыть виджет", self._on_click, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("▶ Старт", lambda: self.core.start()),
            pystray.MenuItem("⏸ Пауза", lambda: self.core.pause()),
            pystray.MenuItem("⏹ Стоп", lambda: self.core.stop()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выход", self.on_quit_app),
        )
        initial_badge = self._format_tray_badge(self.core.remaining_seconds, "idle")
        self.last_rendered_key = ("idle", initial_badge)

        return pystray.Icon(
            name="FocusTimer",
            icon=self._generate_icon_image("idle", initial_badge),
            title=f"Фокус-таймер ({self.sys.os_name}): готов",
            menu=menu,
        )

    def _on_click(self, icon=None, item=None):
        self.root.after(0, self.widget.toggle_visibility)

    def update_status(self, remaining: int, state: str):
        mins, secs = divmod(remaining, 60)
        status_map = {
            "idle": "Готов",
            "running": "Фокус (уведомл. ВЫКЛ)",
            "paused": "Пауза",
        }
        self.icon.title = f"Фокус-таймер: {status_map.get(state)} — {mins:02d}:{secs:02d}"

        badge_text = self._format_tray_badge(remaining, state)
        render_key = (state, badge_text)
        if render_key != self.last_rendered_key:
            self.last_rendered_key = render_key
            self.icon.icon = self._generate_icon_image(state, badge_text)

    def start(self):
        tray_thread = threading.Thread(target=self.icon.run, daemon=True)
        tray_thread.start()

    def stop(self):
        self.icon.stop()
