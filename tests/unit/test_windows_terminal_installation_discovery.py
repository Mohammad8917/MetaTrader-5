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
from metatrader.application.ports.terminal_installation_discovery import (
    InstallationSource,
)


class _RegistryKey:
    def __init__(self, hive: str, path: str) -> None:
        self.hive = hive
        self.path = path

    def __enter__(self) -> _RegistryKey:
        return self

    def __exit__(self, *_: object) -> None:
        return None


class _FakeWinReg(ModuleType):
    HKEY_LOCAL_MACHINE = "HKLM"
    HKEY_CURRENT_USER = "HKCU"
    KEY_READ = 1
    KEY_WOW64_64KEY = 256

    def __init__(self, executable: Path, install_directory: Path) -> None:
        super().__init__("winreg")
        self.executable = executable
        self.install_directory = install_directory
        self.open_access: list[int] = []

    def OpenKey(self, hive: str, path: str, reserved: int, access: int) -> _RegistryKey:
        assert reserved == 0
        self.open_access.append(access)
        return _RegistryKey(hive, path)

    def EnumKey(self, key: _RegistryKey, index: int) -> str:
        if key.path.endswith(r"\Uninstall") and index == 0:
            return "MetaTrader 5"
        raise OSError("no more registry entries")

    def QueryValueEx(self, key: _RegistryKey, value_name: str | None) -> tuple[Any, int]:
        if key.path.endswith(r"\MetaTrader 5") and value_name == "InstallLocation":
            return str(self.install_directory), 1
        if key.path.endswith(r"\MetaTrader 5") and value_name == "DisplayIcon":
            return f'"{self.executable}",0', 1
        if key.path.endswith(r"App Paths\terminal64.exe") and value_name is None:
            return str(self.executable), 1
        raise OSError("registry value not found")


def _make_terminal(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    executable = directory / "terminal64.exe"
    executable.write_bytes(b"not-a-real-pe")
    return executable


def test_standard_roots_find_only_immediate_terminal64_executables(tmp_path: Path) -> None:
    program_files = tmp_path / "ProgramW6432"
    local_programs = tmp_path / "Local" / "Programs"
    expected_program = _make_terminal(program_files / "Broker MT5")
    expected_local = _make_terminal(local_programs / "MetaTrader")
    _make_terminal(program_files / "Nested" / "Child")
    wrong_name = program_files / "Wrong" / "terminal.exe"
    wrong_name.parent.mkdir(parents=True)
    wrong_name.write_bytes(b"not-mt5")
    direct_file = program_files / "not-a-directory"
    program_files.mkdir(parents=True, exist_ok=True)
    direct_file.write_bytes(b"ignored")

    discovery = WindowsTerminalInstallationDiscovery(
        {
            "ProgramW6432": str(program_files),
            "ProgramFiles": str(tmp_path / "ignored"),
            "LOCALAPPDATA": str(tmp_path / "Local"),
        }
    )

    candidates = discovery.discover_installations()

    assert {item.executable_path for item in candidates} == {
        expected_program,
        expected_local,
    }
    by_path = {item.executable_path: item.sources for item in candidates}
    assert by_path[expected_program] == {InstallationSource.PROGRAM_FILES}
    assert by_path[expected_local] == {InstallationSource.LOCAL_APP_DATA}


def test_program_files_fallback_and_missing_local_app_data(tmp_path: Path) -> None:
    expected = _make_terminal(tmp_path / "ProgramFiles" / "MT5")
    discovery = WindowsTerminalInstallationDiscovery(
        {"ProgramFiles": str(tmp_path / "ProgramFiles")}
    )

    candidates = discovery.discover_installations()

    assert len(candidates) == 1
    assert candidates[0].executable_path == expected
    assert candidates[0].sources == {InstallationSource.PROGRAM_FILES}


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


def test_registry_sources_merge_duplicate_installation_and_use_64_bit_view(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    executable = _make_terminal(tmp_path / "Registry MT5")
    fake_registry = _FakeWinReg(executable, executable.parent)
    monkeypatch.setitem(sys.modules, "winreg", fake_registry)

    candidates = WindowsTerminalInstallationDiscovery({}).discover_installations()

    assert len(candidates) == 1
    assert candidates[0].executable_path == executable
    assert candidates[0].sources == {
        InstallationSource.REGISTRY_UNINSTALL,
        InstallationSource.REGISTRY_APP_PATHS,
    }
    assert fake_registry.open_access
    assert set(fake_registry.open_access) == {
        fake_registry.KEY_READ | fake_registry.KEY_WOW64_64KEY
    }


def test_registry_failures_are_non_fatal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BrokenRegistry(_FakeWinReg):
        def OpenKey(self, _hive: str, _path: str, _reserved: int, _access: int) -> _RegistryKey:
            raise OSError("registry unavailable")

    fake_registry = BrokenRegistry(Path("unused") / "terminal64.exe", Path("unused"))
    monkeypatch.setitem(sys.modules, "winreg", fake_registry)

    assert WindowsTerminalInstallationDiscovery({}).discover_installations() == ()


def test_registry_app_path_blank_default_value_is_skipped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BlankAppPathRegistry(_FakeWinReg):
        def EnumKey(self, _key: _RegistryKey, _index: int) -> str:
            raise OSError("no uninstall entries")

        def QueryValueEx(
            self, key: _RegistryKey, value_name: str | None
        ) -> tuple[Any, int]:
            if key.path.endswith(r"App Paths\terminal64.exe") and value_name is None:
                return "  ", 1
            raise OSError("registry value not found")

    fake_registry = BlankAppPathRegistry(Path("unused") / "terminal64.exe", Path("unused"))
    monkeypatch.setitem(sys.modules, "winreg", fake_registry)

    assert WindowsTerminalInstallationDiscovery({}).discover_installations() == ()


def test_origin_file_supports_utf8_utf16_and_rejects_malformed_content(
    tmp_path: Path,
) -> None:
    expected = tmp_path / "MT5"
    assert (
        WindowsTerminalInstallationDiscovery._decode_origin_path(str(expected).encode("utf-8"))
        == expected
    )
    assert (
        WindowsTerminalInstallationDiscovery._decode_origin_path(
            b"\xef\xbb\xbf" + str(expected).encode("utf-8")
        )
        == expected
    )
    assert (
        WindowsTerminalInstallationDiscovery._decode_origin_path(
            b"\xff\xfe" + str(expected).encode("utf-16-le")
        )
        == expected
    )
    assert WindowsTerminalInstallationDiscovery._decode_origin_path(b"\xff") is None
    assert WindowsTerminalInstallationDiscovery._decode_origin_path(b"") is None
    assert WindowsTerminalInstallationDiscovery._decode_origin_path(b"bad\x00path") is None
    assert WindowsTerminalInstallationDiscovery._decode_origin_path(b"  \n") is None


def test_origin_scan_requires_metaquotes_hash_folder_and_existing_executable(
    tmp_path: Path,
) -> None:
    app_data = tmp_path / "AppData"
    terminal_data = app_data / "MetaQuotes" / "Terminal"
    data_directory = terminal_data / "0123456789abcdef0123456789ABCDEF"
    data_directory.mkdir(parents=True)
    executable = _make_terminal(tmp_path / "Custom MT5")
    (data_directory / "origin.txt").write_text(str(executable.parent), encoding="utf-8")
    invalid_directory = terminal_data / "not-a-hash"
    invalid_directory.mkdir()
    (invalid_directory / "origin.txt").write_text(str(tmp_path / "missing"), encoding="utf-8")
    missing_executable_directory = terminal_data / "abcdef0123456789abcdef0123456789"
    missing_executable_directory.mkdir()
    (missing_executable_directory / "origin.txt").write_text(
        str(tmp_path / "not-installed"), encoding="utf-8"
    )
    malformed_origin_directory = terminal_data / "fedcba9876543210fedcba9876543210"
    malformed_origin_directory.mkdir()
    (malformed_origin_directory / "origin.txt").write_bytes(b"\xff")

    candidates = WindowsTerminalInstallationDiscovery(
        {"APPDATA": str(app_data)}
    ).discover_installations()

    assert len(candidates) == 1
    assert candidates[0].executable_path == executable
    assert candidates[0].sources == {InstallationSource.METAQUOTES_ORIGIN}


def test_origin_scan_ignores_missing_appdata_and_unreadable_tree(
    tmp_path: Path,
) -> None:
    assert list(WindowsTerminalInstallationDiscovery({})._origin_installation_directories()) == []
    assert (
        list(
            WindowsTerminalInstallationDiscovery(
                {"APPDATA": str(tmp_path / "missing")}
            )._origin_installation_directories()
        )
        == []
    )


def test_display_icon_parser_handles_supported_and_invalid_values(tmp_path: Path) -> None:
    executable = tmp_path / "Meta Trader" / "terminal64.exe"
    assert (
        WindowsTerminalInstallationDiscovery._display_icon_executable(f'"{executable}",0')
        == executable
    )
    assert (
        WindowsTerminalInstallationDiscovery._display_icon_executable(f"{executable},0")
        == executable
    )
    assert WindowsTerminalInstallationDiscovery._display_icon_executable(None) is None
    assert WindowsTerminalInstallationDiscovery._display_icon_executable('"unterminated') is None
    assert (
        WindowsTerminalInstallationDiscovery._display_icon_executable(
            str(tmp_path / "terminal.exe")
        )
        is None
    )


def test_candidate_filter_rejects_wrong_name_missing_file_and_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert not WindowsTerminalInstallationDiscovery._is_candidate_executable(
        tmp_path / "terminal.exe"
    )
    assert not WindowsTerminalInstallationDiscovery._is_candidate_executable(
        tmp_path / "terminal64.exe"
    )

    link = tmp_path / "link" / "terminal64.exe"
    original_is_file = Path.is_file
    original_is_symlink = Path.is_symlink

    def existing_link(self: Path) -> bool:
        return True if self == link else original_is_file(self)

    def symlink(self: Path) -> bool:
        return True if self == link else original_is_symlink(self)

    monkeypatch.setattr(Path, "is_file", existing_link)
    monkeypatch.setattr(Path, "is_symlink", symlink)
    assert not WindowsTerminalInstallationDiscovery._is_candidate_executable(link)


def test_candidate_path_key_normalizes_equivalent_paths(tmp_path: Path) -> None:
    path = tmp_path / "MetaTrader" / "terminal64.exe"
    alternate = path.parent / "." / "terminal64.exe"
    assert WindowsTerminalInstallationDiscovery._path_key(path) == (
        WindowsTerminalInstallationDiscovery._path_key(alternate)
    )
