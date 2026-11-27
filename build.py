import os
import shutil
import subprocess
import sys
from main import ensure_app_icon


def run_build():
    print("1. Генерация иконки приложения...")
    icon_path = ensure_app_icon("icon.ico")

    print("2. Запуск сборки FocusTimer.exe через PyInstaller...")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconsole",
        "--onefile",
        "--clean",
        f"--icon={icon_path}",
        "--name=FocusTimer",
        "main.py",
    ]

    result = subprocess.run(cmd)
    if result.returncode != 0:
        print("\n[Ошибка] Сборка завершилась с ошибкой. Проверь, установлен ли pyinstaller.")
        sys.exit(result.returncode)

    # Удаляем временный .spec файл и папку build, оставляя только готовый dist/FocusTimer.exe
    if os.path.exists("FocusTimer.spec"):
        os.remove("FocusTimer.spec")
    if os.path.exists("build"):
        shutil.rmtree("build", ignore_errors=True)

    print("\n[Готово] Исполняемый файл собран: dist/FocusTimer.exe")


if __name__ == "__main__":
    run_build()
