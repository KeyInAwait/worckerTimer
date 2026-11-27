import platform
from typing import Protocol


class PlatformAdapterProtocol(Protocol):
    """Единый контракт для любой операционной системы."""

    def set_notifications_enabled(self, enabled: bool) -> None: ...
    def play_alert_sound(self, event: str = "finish") -> None: ...


class FallbackPlatformAdapter:
    """Заглушка для неподдерживаемых ОС."""

    def __init__(self, os_name: str):
        self.os_name = os_name

    def set_notifications_enabled(self, enabled: bool) -> None:
        state = "ВКЛ" if enabled else "ВЫКЛ"
        print(f"[FallbackAdapter:{self.os_name}] Уведомления -> {state}")

    def play_alert_sound(self, event: str = "finish") -> None:
        print("\a", end="", flush=True)


class SystemManager:
    """Определяет текущую ОС и предоставляет нужный системный драйвер."""

    def __init__(self):
        self.os_name = platform.system()
        self.adapter: PlatformAdapterProtocol = self._resolve_adapter()

    def _resolve_adapter(self) -> PlatformAdapterProtocol:
        if self.os_name == "Windows":
            from systems.system_windows import WindowsPlatformAdapter
            return WindowsPlatformAdapter()
        return FallbackPlatformAdapter(self.os_name)

    def set_notifications(self, enabled: bool) -> None:
        self.adapter.set_notifications_enabled(enabled)

    def play_sound(self, event: str = "finish") -> None:
        self.adapter.play_alert_sound(event)

    def get_ui_font_family(self) -> str:
        if self.os_name == "Windows":
            return "Segoe UI"
        elif self.os_name == "Darwin":
            return "Helvetica Neue"
        return "DejaVu Sans"

    def get_widget_anchor(self) -> str:
        return "top_right" if self.os_name == "Darwin" else "bottom_right"
    def is_autostart_enabled(self) -> bool:
        return self.adapter.is_autostart_enabled()

    def set_autostart_enabled(self, enabled: bool) -> bool:
        return self.adapter.set_autostart_enabled(enabled)

    
