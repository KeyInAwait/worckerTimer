import ctypes
import platform
import tkinter as tk
import os

from system_manager import SystemManager
from timer.timer_core import FocusTimerCore
from UI.widget_ui import FocusWidgetWindow
from UI.tray_app import SystemTrayComponent
from PIL import Image, ImageDraw


def enable_high_dpi():
    """Включает Per-Monitor HiDPI рендеринг для 4K-дисплеев в Windows."""
    if platform.system() == "Windows":
        try:
            # 2 = PROCESS_PER_MONITOR_DPI_AWARE (максимальная четкость на 4K)
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def ensure_app_icon(icon_path: str = "icon.ico") -> str:
    """Создает стильную минималистичную иконку приложения, если её еще нет."""
    if not os.path.exists(icon_path):
        size = 256
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # Темная подложка
        draw.rounded_rectangle((12, 12, size - 12, size - 12), radius=56, fill="#1e1e2e", outline="#89b4fa", width=16)
        # Внутреннее кольцо и центральная точка фокуса
        draw.ellipse((64, 64, size - 64, size - 64), outline="#45475a", width=10)
        draw.ellipse((98, 98, size - 98, size - 98), fill="#f38ba8")
        img.save(icon_path, format="ICO", sizes=[(256, 256), (64, 64), (32, 32), (16, 16)])
    return icon_path


class FocusApplication:
    """Главный контроллер приложения."""

    def __init__(self):
        enable_high_dpi()
        self.root = tk.Tk()
        try:
            icon_file = ensure_app_icon()
            self.root.iconbitmap(icon_file)
        except Exception:
            pass

        self.sys_manager = SystemManager()

        self.core = FocusTimerCore(
            system_manager=self.sys_manager,
            default_minutes=25,
            on_tick=self._handle_tick,
            on_finish=self._handle_finish,
        )

        self.widget = FocusWidgetWindow(
            root=self.root,
            timer_core=self.core,
            system_manager=self.sys_manager,
            on_quit_app=self.shutdown,
        )

        self.tray = SystemTrayComponent(
            root=self.root,
            timer_core=self.core,
            widget=self.widget,
            system_manager=self.sys_manager,
            on_quit_app=self.shutdown,
        )

    def _handle_tick(self, remaining: int, total: int, state: str):
        self.widget.update_view(remaining, total, state)
        self.tray.update_status(remaining, state)

    def _handle_finish(self):
        self.root.after(0, self.widget.show)

    def shutdown(self, icon=None, item=None):
        """Корректное завершение работы с возвратом уведомлений."""
        self.core.stop()
        self.sys_manager.set_notifications(True)
        self.tray.stop()
        self.root.after(0, self.root.destroy)

    def run(self):
        self.tray.start()
        self.widget.show()
        self.root.mainloop()


if __name__ == "__main__":
    app = FocusApplication()
    app.run()
