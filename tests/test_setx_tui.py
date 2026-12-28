"""Unit tests for setx-tui validation, registry/process wrappers, and TUI state."""

from __future__ import annotations

import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

_MODULE_PATH = Path(__file__).resolve().parent.parent / "setx-tui.py"
_SPEC = importlib.util.spec_from_file_location("setx_tui", _MODULE_PATH)
assert _SPEC is not None and _SPEC.loader is not None
setx_tui = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(setx_tui)


class ValidationTests(unittest.TestCase):
    def test_validate_var_name_rejects_invalid(self):
        for bad in ("", "FOO=BAR", "12345", "A" * 256, "BAD/NAME"):
            ok, msg = setx_tui._validate_var_name(bad)
            self.assertFalse(ok, f"expected invalid for {bad!r}")
            self.assertTrue(msg)

    def test_validate_var_name_accepts_valid(self):
        for good in ("MY_VAR", "Path", "A1_B2"):
            ok, msg = setx_tui._validate_var_name(good)
            self.assertTrue(ok, f"expected valid for {good!r}: {msg}")
            self.assertEqual(msg, "")

    def test_validate_var_value_rejects_invalid(self):
        for bad in ("line1\nline2", "line1\rline2", "x" * 1025):
            ok, msg = setx_tui._validate_var_value(bad)
            self.assertFalse(ok, f"expected invalid for {bad!r}")
            self.assertTrue(msg)

    def test_validate_var_value_accepts_valid(self):
        for good in ("", "C:\\Program Files\\Tool", "a;b;c"):
            ok, msg = setx_tui._validate_var_value(good)
            self.assertTrue(ok, f"expected valid for {good!r}: {msg}")
            self.assertEqual(msg, "")


class SubprocessWrapperTests(unittest.TestCase):
    @patch.object(setx_tui.subprocess, "run")
    def test_setx_write_user_and_system(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="SUCCESS", stderr="")

        ok, msg = setx_tui.setx_write("user", "FOO", "bar")
        self.assertTrue(ok)
        self.assertEqual(msg, "SUCCESS")
        self.assertEqual(mock_run.call_args[0][0], ["setx", "FOO", "bar"])

        ok, msg = setx_tui.setx_write("system", "FOO", "bar")
        self.assertTrue(ok)
        self.assertEqual(mock_run.call_args[0][0], ["setx", "/M", "FOO", "bar"])

    @patch.object(setx_tui.subprocess, "run")
    def test_setx_write_errors(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="Access denied")
        ok, msg = setx_tui.setx_write("system", "FOO", "bar")
        self.assertFalse(ok)
        self.assertIn("Access denied", msg)

        mock_run.side_effect = subprocess.TimeoutExpired(cmd="setx", timeout=10)
        ok, msg = setx_tui.setx_write("user", "FOO", "bar")
        self.assertFalse(ok)
        self.assertIn("timed out", msg)

        mock_run.side_effect = OSError("missing binary")
        ok, msg = setx_tui.setx_write("user", "FOO", "bar")
        self.assertFalse(ok)
        self.assertIn("Failed to launch setx", msg)

    @patch.object(setx_tui.subprocess, "run")
    def test_setx_delete_user_and_system(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        ok, msg = setx_tui.setx_delete("user", "FOO")
        self.assertTrue(ok)
        self.assertEqual(msg, "Variable deleted.")
        self.assertEqual(
            mock_run.call_args[0][0],
            ["reg", "delete", r"HKCU\Environment", "/v", "FOO", "/f"],
        )

        ok, _ = setx_tui.setx_delete("system", "FOO")
        self.assertTrue(ok)
        self.assertEqual(
            mock_run.call_args[0][0],
            [
                "reg",
                "delete",
                r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
                "/v",
                "FOO",
                "/f",
            ],
        )


class RegistryReadTests(unittest.TestCase):
    def test_win_read_scope_reads_registry_values_and_closes_key(self):
        fake_key = MagicMock()

        def enum_value(key, idx):
            items = [
                ("FOO", "bar", setx_tui.winreg.REG_SZ),
                ("EXPAND", "%FOO%\\bin", setx_tui.winreg.REG_EXPAND_SZ),
            ]
            if idx < len(items):
                return items[idx]
            raise OSError("no more items")

        with (
            patch.object(setx_tui.winreg, "OpenKey", return_value=fake_key),
            patch.object(setx_tui.winreg, "EnumValue", side_effect=enum_value),
            patch.object(setx_tui.winreg, "CloseKey") as mock_close,
        ):
            result = setx_tui._win_read_scope("user")

        self.assertEqual(result, {"FOO": "bar", "EXPAND": "%FOO%\\bin"})
        mock_close.assert_called_once_with(fake_key)


class SetxTuiStateTests(unittest.TestCase):
    def _make_tui(self, initial_vars=None):
        data = initial_vars if initial_vars is not None else {"ALPHA": "1", "BETA": "2"}
        with patch.object(setx_tui, "_win_read_scope", return_value=data):
            return setx_tui.SetxTui()

    def test_list_navigation_and_modes(self):
        tui = self._make_tui()
        self.assertEqual(tui.sel, 0)

        tui.handle("down")
        self.assertEqual(tui.sel, 1)
        tui.handle("up")
        self.assertEqual(tui.sel, 0)

        tui.handle("enter")
        self.assertEqual(tui.mode, "edit")
        self.assertEqual(tui.edit_name, "ALPHA")
        self.assertFalse(tui.edit_is_new)

        tui.handle("esc")
        self.assertEqual(tui.mode, "list")

        tui.handle("a")
        self.assertEqual(tui.mode, "edit")
        self.assertTrue(tui.edit_is_new)
        self.assertEqual(tui.edit_name, "")

        tui.handle("esc")
        tui.handle("d")
        self.assertEqual(tui.mode, "confirm_delete")
        self.assertEqual(tui.pending_delete.name, "ALPHA")

        # ESC in list mode does not quit
        tui.mode = "list"
        tui.handle("esc")
        self.assertEqual(tui.mode, "list")

        with self.assertRaises(SystemExit):
            tui.mode = "list"
            tui.handle("q")

    def test_extended_navigation_and_delete_key(self):
        tui = self._make_tui({"A": "1", "B": "2", "C": "3", "D": "4"})
        tui.handle("end")
        self.assertEqual(tui.sel, 3)
        tui.handle("home")
        self.assertEqual(tui.sel, 0)
        tui.handle("pagedown")
        self.assertGreater(tui.sel, 0)
        tui.handle("pageup")
        self.assertEqual(tui.sel, 0)
        tui.handle("delete")
        self.assertEqual(tui.mode, "confirm_delete")
        self.assertEqual(tui.pending_delete.name, "A")

    def test_search_filter_mode(self):
        tui = self._make_tui({"PATH": "C:\\bin", "TEMP": "C:\\tmp", "USER": "alice"})
        tui.handle("/")
        self.assertEqual(tui.mode, "search")
        for ch in "bin":
            tui.handle(ch)
        tui.handle("enter")
        self.assertEqual(tui.mode, "list")
        self.assertEqual([v.name for v in tui._filtered_vars()], ["PATH"])
        tui.handle("esc")
        self.assertEqual(tui.filter_query, "")
        self.assertEqual(len(tui._filtered_vars()), 3)

    def test_select_var_by_name_uses_filtered_index(self):
        tui = self._make_tui({"ALPHA": "1", "BETA": "2", "GAMMA": "3"})
        tui.filter_query = "GAM"
        tui._select_var_by_name("GAMMA")
        self.assertEqual(tui.sel, 0)
        self.assertEqual(tui._filtered_vars()[tui.sel].name, "GAMMA")

    def test_edit_cursor_movement_and_midstring_edits(self):
        tui = self._make_tui({"FOO": "ac"})
        tui.handle("enter")
        tui.handle("tab")  # move to value ("ac"), cursor at end (2)
        tui.handle("left")
        tui.handle("b")
        self.assertEqual(tui.edit_value, "abc")
        tui.handle("home")
        tui.handle("delete")
        self.assertEqual(tui.edit_value, "bc")
        tui.handle("end")
        tui.handle("d")
        self.assertEqual(tui.edit_value, "bcd")

    def test_relaunch_elevated_passes_system_flag(self):
        tui = self._make_tui({"ALPHA": "1"})
        with (
            patch.object(setx_tui, "_win_is_admin", return_value=False),
            patch.object(setx_tui.ctypes.windll.shell32, "ShellExecuteW", return_value=42) as mock_exec,
            patch.object(setx_tui.sys, "argv", ["setx-tui.py"]),
            self.assertRaises(SystemExit),
        ):
            tui._relaunch_elevated(target_system=True)
        params = mock_exec.call_args[0][3]
        self.assertIn("--system", params)

    def test_norm_preserves_uppercase_printable_chars(self):
        self.assertEqual(setx_tui.SetxTui._norm("A"), "A")
        self.assertEqual(setx_tui.SetxTui._norm("z"), "z")
        self.assertEqual(setx_tui.SetxTui._norm("ENTER"), "enter")
        self.assertEqual(setx_tui.SetxTui._norm("\r"), "enter")

    def test_uppercase_typing_and_case_insensitive_commands(self):
        tui = self._make_tui({"ALPHA": "1"})
        tui.handle("A")  # uppercase command in list mode
        self.assertEqual(tui.mode, "edit")
        for ch in "MyVar":
            tui.handle(ch)
        tui.handle("tab")
        for ch in "ValUe":
            tui.handle(ch)
        self.assertEqual(tui.edit_name, "MyVar")
        self.assertEqual(tui.edit_value, "ValUe")

    def test_edit_field_typing_and_commit(self):
        tui = self._make_tui({"ALPHA": "1"})
        tui.handle("a")
        for ch in "NEW_VAR":
            tui.handle(ch)
        tui.handle("backspace")
        tui.handle("R")
        tui.handle("tab")
        for ch in "hello":
            tui.handle(ch)
        tui.handle("space")
        for ch in "world":
            tui.handle(ch)

        self.assertEqual(tui.edit_name, "NEW_VAR")
        self.assertEqual(tui.edit_value, "hello world")

        with (
            patch.object(
                setx_tui,
                "_win_read_scope",
                side_effect=[{"ALPHA": "1"}, {"ALPHA": "1", "NEW_VAR": "hello world"}, {"ALPHA": "1", "NEW_VAR": "hello world"}],
            ),
            patch.object(setx_tui, "setx_write", return_value=(True, "SUCCESS")),
        ):
            tui.handle("enter")

        self.assertEqual(tui.mode, "list")
        self.assertEqual(tui.status_kind, "ok")
        self.assertEqual(tui.vars[tui.sel].name, "NEW_VAR")

    def test_confirm_delete_commit(self):
        tui = self._make_tui({"ALPHA": "1"})
        tui.handle("d")
        with (
            patch.object(setx_tui, "setx_delete", return_value=(True, "Variable deleted.")),
            patch.object(setx_tui, "_win_read_scope", return_value={}),
        ):
            tui.handle("y")

        self.assertEqual(tui.mode, "list")
        self.assertEqual(tui.status_kind, "ok")
        self.assertEqual(tui.vars, [])


if __name__ == "__main__":
    unittest.main()
