import threading
import time
from typing import Callable, Optional
from system_manager import SystemManager


class FocusTimerCore:
    """Кроссплатформенное ядро таймера фокусировки."""

    def __init__(
        self,
        system_manager: SystemManager,
        default_minutes: int = 25,
        on_tick: Optional[Callable[[int, int, str], None]] = None,
        on_finish: Optional[Callable[[], None]] = None,
    ):
        self.sys = system_manager
        self.total_seconds = default_minutes * 60
        self.remaining_seconds = self.total_seconds
        self.state = "idle"  # 'idle' | 'running' | 'paused'
        self.sound_enabled = True

        self.on_tick = on_tick
        self.on_finish = on_finish

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def toggle_sound(self) -> bool:
        """Переключает звук и возвращает новое состояние."""
        self.sound_enabled = not self.sound_enabled
        return self.sound_enabled

    def _trigger_sound(self, event: str) -> None:
        if self.sound_enabled:
            threading.Thread(
                target=self.sys.play_sound, args=(event,), daemon=True
            ).start()

    def set_duration(self, minutes: int) -> None:
        if self.state == "running":
            self.stop(silent=True)
        minutes = max(1, min(minutes, 999))
        self.total_seconds = minutes * 60
        self.remaining_seconds = self.total_seconds
        self.state = "idle"
        self._notify_tick()

    def start(self) -> None:
        if self.state == "running":
            return
        if self.remaining_seconds <= 0:
            self.remaining_seconds = self.total_seconds

        self.state = "running"
        self.sys.set_notifications(False)
        self._trigger_sound("start")
        self._stop_event.clear()
        self._notify_tick()

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def pause(self) -> None:
        if self.state != "running":
            return
        self.state = "paused"
        self._stop_event.set()
        self.sys.set_notifications(True)
        self._notify_tick()

    def stop(self, silent: bool = False) -> None:
        was_active = self.state in ("running", "paused")
        self.state = "idle"
        self._stop_event.set()
        self.remaining_seconds = self.total_seconds
        self.sys.set_notifications(True)
        if was_active and not silent:
            self._trigger_sound("stop")
        self._notify_tick()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set() and self.remaining_seconds > 0:
            time.sleep(1)
            if self._stop_event.is_set():
                return
            self.remaining_seconds -= 1
            self._notify_tick()

        if self.remaining_seconds <= 0 and not self._stop_event.is_set():
            self.state = "idle"
            self.remaining_seconds = self.total_seconds
            self.sys.set_notifications(True)
            self._trigger_sound("finish")
            self._notify_tick()
            if self.on_finish:
                self.on_finish()

    def _notify_tick(self) -> None:
        if self.on_tick:
            self.on_tick(self.remaining_seconds, self.total_seconds, self.state)
