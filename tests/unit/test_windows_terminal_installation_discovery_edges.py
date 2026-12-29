from __future__ import annotations

import builtins
import sys
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import pytest

from metatrader.adapters.windows.terminal_installation_discovery import (
    WindowsTerminalInstallationDiscovery,
)


def test_registry_import_failure_is_handled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_import = builtins.__import__

    def import_without_winreg(
        name: str,
        globals_: dict[str, Any] | None = None,
        locals_: dict[str, Any] | None = None,
        fromlist: tuple[str, ...] = (),
        level: int = 0,
    ) -> Any:
        if name == "winreg":
            raise ImportError("Windows registry is unavailable")
        return original_import(name, globals_, locals_, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", import_without_winreg)

    assert WindowsTerminalInstallationDiscovery({}).discover_installations() == ()


def test_registry_child_open_failure_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _Key:
        def __init__(self, path: str) -> None:
            self.path = path

        def __enter__(self) -> _Key:
            return self

        def __exit__(self, *_: object) -> None:
            return None

    class BrokenChildRegistry(ModuleType):
        HKEY_LOCAL_MACHINE = "HKLM"
        HKEY_CURRENT_USER = "HKCU"
        KEY_READ = 1
        KEY_WOW64_64KEY = 256

        def __init__(self) -> None:
            super().__init__("winreg")

        def OpenKey(self, _hive: str, path: str, _reserved: int, _access: int) -> _Key:
            if path.endswith(r"\Uninstall"):
                return _Key(path)
            raise OSError("child key inaccessible")

        def EnumKey(self, _key: _Key, index: int) -> str:
            if index == 0:
                return "MT5"
            raise OSError("end of keys")

        def QueryValueEx(self, _key: object, _value_name: str | None) -> tuple[str, int]:
            raise OSError("no value")

    monkeypatch.setitem(sys.modules, "winreg", BrokenChildRegistry())

    assert WindowsTerminalInstallationDiscovery({}).discover_installations() == ()


def test_registry_query_value_rejects_non_string_and_blank_values() -> None:
    class Registry:
        @staticmethod
        def QueryValueEx(_key: object, value_name: str | None) -> tuple[object, int]:
            if value_name == "number":
                return 42, 1
            if value_name == "blank":
                return "  ", 1
            raise OSError("missing")

    assert (
        WindowsTerminalInstallationDiscovery._query_string(Registry(), object(), "number") is None
    )
    assert WindowsTerminalInstallationDiscovery._query_string(Registry(), object(), "blank") is None
    assert (
        WindowsTerminalInstallationDiscovery._query_string(Registry(), object(), "missing") is None
    )


def test_immediate_child_scan_handles_inaccessible_root_and_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "root"
    child = root / "child"
    child.mkdir(parents=True)
    original_iterdir = Path.iterdir
    original_is_dir = Path.is_dir

    def inaccessible_root(self: Path):
        if self == root:
            raise PermissionError("root denied")
        return original_iterdir(self)

    monkeypatch.setattr(Path, "iterdir", inaccessible_root)
    assert list(WindowsTerminalInstallationDiscovery._immediate_child_directories(root)) == []

    def inaccessible_child(self: Path) -> bool:
        if self == child:
            raise PermissionError("child denied")
        return original_is_dir(self)

    monkeypatch.setattr(Path, "iterdir", original_iterdir)
    monkeypatch.setattr(Path, "is_dir", inaccessible_child)
    assert list(WindowsTerminalInstallationDiscovery._immediate_child_directories(root)) == []


def test_origin_scan_handles_inaccessible_root_non_directory_and_unreadable_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_data = tmp_path / "AppData"
    terminal_root = app_data / "MetaQuotes" / "Terminal"
    data_directory = terminal_root / "0123456789abcdef0123456789abcdef"
    data_directory.mkdir(parents=True)
    origin_file = data_directory / "origin.txt"
    origin_file.write_text(str(tmp_path), encoding="utf-8")
    discovery = WindowsTerminalInstallationDiscovery({"APPDATA": str(app_data)})
    original_iterdir = Path.iterdir
    original_is_dir = Path.is_dir
    original_read_bytes = Path.read_bytes

    def inaccessible_root(self: Path):
        if self == terminal_root:
            raise PermissionError("terminal data root denied")
        return original_iterdir(self)

    monkeypatch.setattr(Path, "iterdir", inaccessible_root)
    assert list(discovery._origin_installation_directories()) == []

    monkeypatch.setattr(Path, "iterdir", original_iterdir)

    def not_a_directory(self: Path) -> bool:
        if self == data_directory:
            return False
        return original_is_dir(self)

    monkeypatch.setattr(Path, "is_dir", not_a_directory)
    assert list(discovery._origin_installation_directories()) == []

    def unreadable_origin(self: Path) -> bytes:
        if self == origin_file:
            raise PermissionError("origin file denied")
        return original_read_bytes(self)

    monkeypatch.setattr(Path, "is_dir", original_is_dir)
    monkeypatch.setattr(Path, "read_bytes", unreadable_origin)
    assert list(discovery._origin_installation_directories()) == []


def test_candidate_file_check_handles_os_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    executable = tmp_path / "terminal64.exe"

    def inaccessible_file(self: Path) -> bool:
        if self == executable:
            raise PermissionError("file denied")
        return False

    monkeypatch.setattr(Path, "is_file", inaccessible_file)
    assert not WindowsTerminalInstallationDiscovery._is_candidate_executable(executable)


def test_standard_root_selection_omits_empty_environment_values() -> None:
    assert list(WindowsTerminalInstallationDiscovery({})._standard_roots()) == []
    assert (
        list(
            WindowsTerminalInstallationDiscovery(
                {"ProgramW6432": "", "ProgramFiles": "", "LOCALAPPDATA": ""}
            )._standard_roots()
        )
        == []
    )
