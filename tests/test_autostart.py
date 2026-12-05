"""Tests for core.autostart (using mocked winreg so host registry is never touched)."""

from pathlib import Path
import tempfile
import unittest
from unittest import mock

import core.autostart as autostart


class _DummyKey:
    def __init__(self, store: dict[str, str]) -> None:
        self._store = store

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class AutoStartTests(unittest.TestCase):
    def test_build_launch_command_frozen_and_script(self) -> None:
        frozen_cmd = autostart.build_launch_command(
            executable=r"C:\Program Files\MoyuCard\MoyuSalaryCard.exe",
            frozen=True,
        )
        self.assertTrue(frozen_cmd.startswith('"'))
        self.assertTrue(frozen_cmd.endswith('MoyuSalaryCard.exe"'))

        with tempfile.TemporaryDirectory() as tmp:
            scripts_dir = Path(tmp) / "Scripts"
            scripts_dir.mkdir()
            py_exe = scripts_dir / "python.exe"
            pyw_exe = scripts_dir / "pythonw.exe"
            py_exe.write_text("", encoding="utf-8")
            pyw_exe.write_text("", encoding="utf-8")
            main_py = Path(tmp) / "main.py"
            main_py.write_text("", encoding="utf-8")

            cmd = autostart.build_launch_command(
                executable=str(py_exe),
                script_path=main_py,
                frozen=False,
            )
            self.assertIn("pythonw.exe", cmd)
            self.assertEqual(cmd, f'"{pyw_exe.resolve()}" "{main_py.resolve()}"')

    def test_registry_enable_query_disable_and_error_handling(self) -> None:
        store: dict[str, str] = {}

        fake_winreg = mock.MagicMock()
        fake_winreg.HKEY_CURRENT_USER = 1
        fake_winreg.KEY_READ = 2
        fake_winreg.KEY_SET_VALUE = 4
        fake_winreg.REG_SZ = 1
        fake_winreg.OpenKey.side_effect = lambda *_args: _DummyKey(store)
        fake_winreg.CreateKeyEx.side_effect = lambda *_args: _DummyKey(store)

        def _query(_key, name):
            if name not in store:
                raise FileNotFoundError(name)
            return (store[name], 1)

        def _set(_key, name, _res, _typ, val):
            store[name] = val

        def _delete(_key, name):
            if name not in store:
                raise FileNotFoundError(name)
            del store[name]

        fake_winreg.QueryValueEx.side_effect = _query
        fake_winreg.SetValueEx.side_effect = _set
        fake_winreg.DeleteValue.side_effect = _delete

        with mock.patch.object(autostart, "winreg", fake_winreg):
            self.assertFalse(autostart.is_autostart_enabled())
            ok, err = autostart.set_autostart_enabled(True, command='"C:\\app.exe"')
            self.assertTrue(ok)
            self.assertEqual(err, "")
            self.assertTrue(autostart.is_autostart_enabled())
            self.assertEqual(store[autostart.APP_RUN_NAME], '"C:\\app.exe"')

            ok2, err2 = autostart.set_autostart_enabled(False)
            self.assertTrue(ok2)
            self.assertEqual(err2, "")
            self.assertFalse(autostart.is_autostart_enabled())

            # Deleting when already absent succeeds cleanly
            ok3, err3 = autostart.set_autostart_enabled(False)
            self.assertTrue(ok3)
            self.assertEqual(err3, "")

            # Registry OSError returns friendly failure tuple
            fake_winreg.CreateKeyEx.side_effect = OSError("Access denied")
            ok4, err4 = autostart.set_autostart_enabled(True, command='"C:\\app.exe"')
            self.assertFalse(ok4)
            self.assertIn("设置开机自启失败", err4)


if __name__ == "__main__":
    unittest.main()
