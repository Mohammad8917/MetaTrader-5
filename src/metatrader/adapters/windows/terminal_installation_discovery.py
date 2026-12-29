from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

from metatrader.application.ports.terminal_installation_discovery import (
    InstallationSource,
    TerminalInstallationCandidate,
)

_ORIGIN_DIRECTORY_PATTERN = re.compile(r"[0-9a-fA-F]{32}\Z")
_TERMINAL_EXECUTABLE = "terminal64.exe"
_UNINSTALL_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
_APP_PATHS_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\terminal64.exe"


class WindowsTerminalInstallationDiscovery:
    """Read-only MT5 installation discovery using three bounded Windows sources.

    This adapter only locates candidate paths. It does not validate PE signatures,
    inspect running processes, launch MT5, access broker data, or control its UI.
    """

    def __init__(self, environment: Mapping[str, str] | None = None) -> None:
        self._environment = os.environ if environment is None else environment

    def discover_installations(self) -> tuple[TerminalInstallationCandidate, ...]:
        discovered: dict[str, tuple[Path, set[InstallationSource]]] = {}

        for directory, source in self._registry_installation_directories():
            self._add_directory_candidate(discovered, directory, source)

        for root, source in self._standard_roots():
            for directory in self._immediate_child_directories(root):
                self._add_directory_candidate(discovered, directory, source)

        for directory in self._origin_installation_directories():
            self._add_directory_candidate(
                discovered, directory, InstallationSource.METAQUOTES_ORIGIN
            )

        candidates = (
            TerminalInstallationCandidate(path, frozenset(sources))
            for path, sources in discovered.values()
        )
        return tuple(sorted(candidates, key=lambda item: self._path_key(item.executable_path)))

    def _registry_installation_directories(
        self,
    ) -> Iterator[tuple[Path, InstallationSource]]:
        try:
            import winreg
        except ImportError:
            return

        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        registry_locations = (
            (_UNINSTALL_KEY, InstallationSource.REGISTRY_UNINSTALL),
            (_APP_PATHS_KEY, InstallationSource.REGISTRY_APP_PATHS),
        )
        hives = (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER)

        for hive in hives:
            for key_path, source in registry_locations:
                try:
                    with winreg.OpenKey(hive, key_path, 0, access) as key:
                        if source is InstallationSource.REGISTRY_UNINSTALL:
                            yield from self._uninstall_directories(winreg, key, hive, access)
                        else:
                            executable = self._query_string(winreg, key, None)
                            if executable is not None:
                                yield Path(executable).parent, source
                except OSError:
                    continue

    def _uninstall_directories(
        self,
        winreg: object,
        root_key: object,
        hive: int,
        access: int,
    ) -> Iterator[tuple[Path, InstallationSource]]:
        index = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(root_key, index)  # type: ignore[attr-defined]
            except OSError:
                return
            index += 1

            try:
                with winreg.OpenKey(  # type: ignore[attr-defined]
                    hive, f"{_UNINSTALL_KEY}\\{subkey_name}", 0, access
                ) as subkey:
                    install_location = self._query_string(winreg, subkey, "InstallLocation")
                    if install_location is not None:
                        yield Path(install_location), InstallationSource.REGISTRY_UNINSTALL

                    display_icon = self._query_string(winreg, subkey, "DisplayIcon")
                    icon_executable = self._display_icon_executable(display_icon)
                    if icon_executable is not None:
                        yield icon_executable.parent, InstallationSource.REGISTRY_UNINSTALL
            except OSError:
                continue

    @staticmethod
    def _query_string(winreg: object, key: object, value_name: str | None) -> str | None:
        try:
            value = winreg.QueryValueEx(key, value_name)[0]  # type: ignore[attr-defined]
        except OSError:
            return None
        if not isinstance(value, str) or not value.strip():
            return None
        return os.path.expandvars(value.strip())

    @staticmethod
    def _display_icon_executable(value: str | None) -> Path | None:
        if value is None:
            return None
        candidate = value.strip()
        if candidate.startswith('"'):
            closing_quote = candidate.find('"', 1)
            if closing_quote < 0:
                return None
            candidate = candidate[1:closing_quote]
        else:
            candidate = candidate.split(",", maxsplit=1)[0].strip()
        executable = Path(candidate)
        if executable.name.casefold() != _TERMINAL_EXECUTABLE:
            return None
        return executable

    def _standard_roots(self) -> Iterator[tuple[Path, InstallationSource]]:
        program_files = self._environment.get("ProgramW6432") or self._environment.get(
            "ProgramFiles"
        )
        if program_files:
            yield Path(program_files), InstallationSource.PROGRAM_FILES

        local_app_data = self._environment.get("LOCALAPPDATA")
        if local_app_data:
            yield Path(local_app_data) / "Programs", InstallationSource.LOCAL_APP_DATA

    @staticmethod
    def _immediate_child_directories(root: Path) -> Iterator[Path]:
        try:
            children = sorted(root.iterdir(), key=lambda path: path.name.casefold())
        except OSError:
            return
        for child in children:
            try:
                if child.is_dir():
                    yield child
            except OSError:
                continue

    def _origin_installation_directories(self) -> Iterator[Path]:
        app_data = self._environment.get("APPDATA")
        if not app_data:
            return

        terminal_data_root = Path(app_data) / "MetaQuotes" / "Terminal"
        try:
            data_directories = sorted(
                terminal_data_root.iterdir(), key=lambda path: path.name.casefold()
            )
        except OSError:
            return

        for data_directory in data_directories:
            if not _ORIGIN_DIRECTORY_PATTERN.fullmatch(data_directory.name):
                continue
            try:
                if not data_directory.is_dir():
                    continue
                origin_content = (data_directory / "origin.txt").read_bytes()
            except OSError:
                continue

            installation_path = self._decode_origin_path(origin_content)
            if installation_path is not None:
                yield installation_path

    @staticmethod
    def _decode_origin_path(content: bytes) -> Path | None:
        try:
            if content.startswith(b"\xff\xfe"):
                decoded = content[2:].decode("utf-16-le", errors="strict")
            elif content.startswith(b"\xef\xbb\xbf"):
                decoded = content[3:].decode("utf-8", errors="strict")
            else:
                decoded = content.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return None

        value = decoded.strip()
        if not value or "\x00" in value:
            return None
        return Path(os.path.expandvars(value))

    @staticmethod
    def _add_directory_candidate(
        discovered: dict[str, tuple[Path, set[InstallationSource]]],
        directory: Path,
        source: InstallationSource,
    ) -> None:
        executable = directory / _TERMINAL_EXECUTABLE
        if not WindowsTerminalInstallationDiscovery._is_candidate_executable(executable):
            return

        key = WindowsTerminalInstallationDiscovery._path_key(executable)
        existing = discovered.get(key)
        if existing is None:
            discovered[key] = (executable, {source})
        else:
            existing[1].add(source)

    @staticmethod
    def _is_candidate_executable(executable: Path) -> bool:
        if executable.name.casefold() != _TERMINAL_EXECUTABLE:
            return False
        try:
            return executable.is_file() and not executable.is_symlink()
        except OSError:
            return False

    @staticmethod
    def _path_key(path: Path) -> str:
        return os.path.normcase(os.path.abspath(os.fspath(path)))
