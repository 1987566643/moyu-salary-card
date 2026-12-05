"""Windows HKCU Run-key auto-start management."""

from __future__ import annotations

from pathlib import Path
import sys

if sys.platform == "win32":
    import winreg
else:  # pragma: no cover
    winreg = None  # type: ignore[assignment]

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_RUN_NAME = "MoyuSalaryCard"


def build_launch_command(
    executable: str | None = None,
    script_path: Path | None = None,
    frozen: bool | None = None,
) -> str:
    """Build a quoted Windows Run-key command using pythonw.exe when running from source."""
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    exe = Path(executable or sys.executable).resolve()
    if is_frozen:
        return f'"{exe}"'

    if exe.name.lower() == "python.exe":
        pythonw = exe.with_name("pythonw.exe")
        if pythonw.exists():
            exe = pythonw

    script = Path(
        script_path or (Path(__file__).resolve().parent.parent / "main.py")
    ).resolve()
    return f'"{exe}" "{script}"'


def is_autostart_enabled(app_name: str = APP_RUN_NAME) -> bool:
    """Return True if the HKCU Run registry entry exists and is non-empty."""
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, app_name)
            return bool(isinstance(value, str) and value.strip())
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart_enabled(
    enabled: bool,
    app_name: str = APP_RUN_NAME,
    command: str | None = None,
) -> tuple[bool, str]:
    """Enable or disable HKCU Run-key startup launch."""
    if winreg is None:
        return (False, "当前系统不支持 Windows 注册表自启")

    try:
        if enabled:
            cmd = command or build_launch_command()
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
        else:
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
                ) as key:
                    winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
        return (True, "")
    except OSError as exc:
        return (False, f"设置开机自启失败：{exc}")
