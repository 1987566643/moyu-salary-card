"""Win32 system-wide global hotkey registration and Qt native event filter."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import sys

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, Signal

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
HOTKEY_ID = 0x4D59  # 'MY'

_MODIFIER_MAP: dict[str, int] = {
    "ALT": MOD_ALT,
    "CTRL": MOD_CONTROL,
    "CONTROL": MOD_CONTROL,
    "SHIFT": MOD_SHIFT,
    "WIN": MOD_WIN,
    "META": MOD_WIN,
}

_MODIFIER_CANONICAL: dict[int, str] = {
    MOD_CONTROL: "Ctrl",
    MOD_ALT: "Alt",
    MOD_SHIFT: "Shift",
    MOD_WIN: "Win",
}

_SPECIAL_VK_MAP: dict[str, int] = {
    "SPACE": 0x20,
    "TAB": 0x09,
    "~": 0xC0,
    "`": 0xC0,
    "OEM_3": 0xC0,
}
for _fn in range(1, 13):
    _SPECIAL_VK_MAP[f"F{_fn}"] = 0x70 + (_fn - 1)


def parse_hotkey(spec: str) -> tuple[int, int]:
    """Parse a shortcut string like 'Alt+Q' into (win32_modifiers, virtual_key)."""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError("快捷键不能为空")

    parts = [p.strip() for p in spec.split("+") if p.strip()]
    if not parts:
        raise ValueError("快捷键格式无效")

    modifiers = 0
    main_keys: list[str] = []
    for part in parts:
        upper = part.upper()
        if upper in _MODIFIER_MAP:
            modifiers |= _MODIFIER_MAP[upper]
        else:
            main_keys.append(upper)

    if len(main_keys) != 1:
        raise ValueError("请设置一个有效的按键组合（例如 Alt+Q 或 Ctrl+Alt+H）")

    key = main_keys[0]
    vk: int | None = None
    is_function_key = False

    if key in _SPECIAL_VK_MAP:
        vk = _SPECIAL_VK_MAP[key]
        is_function_key = key.startswith("F") and key[1:].isdigit()
    elif len(key) == 1 and ("A" <= key <= "Z" or "0" <= key <= "9"):
        vk = ord(key)

    if vk is None:
        raise ValueError(f"不支持的按键：{key}")

    if modifiers == 0 and not is_function_key:
        raise ValueError("普通按键必须搭配修饰键（如 Alt、Ctrl 或 Shift）")

    return (modifiers | MOD_NOREPEAT, vk)


def canonicalize_hotkey(spec: str) -> str:
    """Validate and return a clean canonical representation of a hotkey string."""
    mods, vk = parse_hotkey(spec)
    ordered_mods = [
        label for bit, label in _MODIFIER_CANONICAL.items() if mods & bit
    ]
    key_label = ""
    if 0x70 <= vk <= 0x7B:
        key_label = f"F{vk - 0x70 + 1}"
    elif vk == 0x20:
        key_label = "Space"
    elif vk == 0x09:
        key_label = "Tab"
    elif vk == 0xC0:
        key_label = "~"
    else:
        key_label = chr(vk)
    return "+".join([*ordered_mods, key_label])


if sys.platform == "win32":
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    _user32.RegisterHotKey.restype = wintypes.BOOL
    _user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.UnregisterHotKey.restype = wintypes.BOOL
else:  # pragma: no cover - non-Windows fallback
    _user32 = None


class _HotkeyNativeFilter(QAbstractNativeEventFilter):
    def __init__(self, hotkey_id: int, callback) -> None:
        super().__init__()
        self._hotkey_id = hotkey_id
        self._callback = callback

    def nativeEventFilter(self, eventType, message):  # type: ignore[override]
        if eventType in (b"windows_generic_MSG", "windows_generic_MSG") and message is not None:
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam == self._hotkey_id:
                self._callback()
                return True, 0
        return False, 0


class GlobalHotkeyManager(QObject):
    """Thread-level Win32 global hotkey manager tied to the Qt event loop."""

    triggered = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._registered = False
        self._current_spec = ""
        self._filter: _HotkeyNativeFilter | None = None

    @property
    def current_spec(self) -> str:
        return self._current_spec

    @property
    def is_registered(self) -> bool:
        return self._registered

    def register(self, spec: str) -> tuple[bool, str]:
        """Parse and register a system-wide global hotkey."""
        try:
            mods, vk = parse_hotkey(spec)
            canonical = canonicalize_hotkey(spec)
        except ValueError as exc:
            return (False, str(exc))

        if _user32 is None:
            return (False, "当前系统不支持 Win32 全局热键")

        self.unregister()

        app = QCoreApplication.instance()
        if app is not None and self._filter is None:
            self._filter = _HotkeyNativeFilter(HOTKEY_ID, self.triggered.emit)
            app.installNativeEventFilter(self._filter)

        ok = bool(_user32.RegisterHotKey(None, HOTKEY_ID, mods, vk))
        if not ok:
            err = ctypes.get_last_error()
            if err == 1409:
                return (False, f"快捷键 {canonical} 已被其他程序占用")
            return (False, f"注册快捷键 {canonical} 失败 (错误码 {err})")

        self._registered = True
        self._current_spec = canonical
        return (True, "")

    def unregister(self) -> None:
        """Unregister the active global hotkey if registered."""
        if _user32 is not None and self._registered:
            _user32.UnregisterHotKey(None, HOTKEY_ID)
        self._registered = False
        self._current_spec = ""

    def cleanup(self) -> None:
        """Unregister hotkey and remove native event filter."""
        self.unregister()
        app = QCoreApplication.instance()
        if app is not None and self._filter is not None:
            app.removeNativeEventFilter(self._filter)
            self._filter = None
