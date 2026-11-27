import io
import math
import struct
import wave
import winreg
import winsound


class WindowsPlatformAdapter:
    """Реализация системных вызовов специально для Windows."""

    REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\PushNotifications"
    _sound_cache: dict[str, bytes] = {}

    RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
    APP_REG_NAME = "FocusTrayTimer"

    def is_autostart_enabled(self) -> bool:
        """Проверяет, добавлено ли приложение в автозагрузку Windows."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, self.RUN_REG_PATH, 0, winreg.KEY_READ
            ) as key:
                winreg.QueryValueEx(key, self.APP_REG_NAME)
                return True
        except FileNotFoundError:
            return False
        except Exception:
            return False

    def set_autostart_enabled(self, enabled: bool) -> bool:
        """Включает или выключает автозагрузку через реестр текущего пользователя (работает и для .py, и для .exe)."""
        import os
        import sys

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, self.RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                if enabled:
                    if getattr(sys, "frozen", False):
                        cmd = f'"{sys.executable}"'
                    else:
                        py_dir = os.path.dirname(sys.executable)
                        pythonw = os.path.join(py_dir, "pythonw.exe")
                        exe = pythonw if os.path.exists(pythonw) else sys.executable
                        script = os.path.abspath(sys.argv[0])
                        cmd = f'"{exe}" "{script}"'
                    winreg.SetValueEx(key, self.APP_REG_NAME, 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(key, self.APP_REG_NAME)
                    except FileNotFoundError:
                        pass
            return self.is_autostart_enabled()
        except Exception as e:
            print(f"[WindowsAdapter] Ошибка настройки автозагрузки: {e}")
            return False



    def set_notifications_enabled(self, enabled: bool) -> None:
        """Включает или выключает всплывающие уведомления через реестр Windows."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, self.REG_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(
                    key, "ToastEnabled", 0, winreg.REG_DWORD, 1 if enabled else 0
                )
        except Exception as e:
            print(f"[WindowsAdapter] Ошибка доступа к реестру: {e}")

    @staticmethod
    def _build_velvet_chime_wav(notes: list[tuple[float, float, float]]) -> bytes:
        """
        Генерирует глубокий, округлый и бархатный звук (в стиле умных колонок / Bluetooth-уведомлений)
        без звонких высоких частот.
        """
        sample_rate = 44100
        total_duration = max(start + dur for _, start, dur in notes) + 0.08
        num_samples = int(sample_rate * total_duration)

        mix = [0.0] * num_samples

        for freq, start_time, duration in notes:
            start_idx = int(start_time * sample_rate)
            note_samples = int(duration * sample_rate)

            for i in range(note_samples):
                idx = start_idx + i
                if idx >= num_samples:
                    break
                t = i / sample_rate

                # Плавная, округлая атака (35 мс) без резкого удара + мягкое затухание
                attack = 0.5 * (1.0 - math.cos(math.pi * min(1.0, t / 0.035)))
                decay = math.exp(-t * 6.5)
                envelope = attack * decay

                # Основной теплый тон + легкий суб-обертон на октаву ниже для глубины
                tone = (
                    1.0 * math.sin(2 * math.pi * freq * t)
                    + 0.35 * math.sin(2 * math.pi * (freq * 0.5) * t)
                )
                mix[idx] += envelope * tone

        # Умеренная комфортная громкость (не бьет по ушам в наушниках)
        peak = max((abs(s) for s in mix), default=1.0) or 1.0
        scale = 8500.0 / peak

        frames = bytearray()
        for sample in mix:
            val = int(max(-32767, min(32767, sample * scale)))
            frames.extend(struct.pack("<h", val))

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))

        return buf.getvalue()

    def play_alert_sound(self, event: str = "finish") -> None:
        """Проигрывает бархатный сигнал для старта, стопа или завершения."""
        # Формат: (частота_Гц, задержка_старта_сек, длительность_затухания_сек)
        presets = {
            "start": [
                (349.23, 0.00, 0.38),  # F4 (мягкий низкий старт)
                (523.25, 0.11, 0.52),  # C5 (округлый подъем на квинту)
            ],
            "stop": [
                (523.25, 0.00, 0.38),  # C5
                (349.23, 0.11, 0.55),  # F4 (мягкий спад вниз)
            ],
            "finish": [
                (349.23, 0.00, 0.45),  # F4
                (440.00, 0.12, 0.50),  # A4
                (523.25, 0.24, 0.70),  # C5 (спокойный мажорный трезвучный перекат)
            ],
        }

        try:
            if event not in self._sound_cache:
                notes = presets.get(event, presets["finish"])
                self._sound_cache[event] = self._build_velvet_chime_wav(notes)

            winsound.PlaySound(self._sound_cache[event], winsound.SND_MEMORY)
        except Exception as e:
            print(f"[WindowsAdapter] Ошибка воспроизведения звука: {e}")
