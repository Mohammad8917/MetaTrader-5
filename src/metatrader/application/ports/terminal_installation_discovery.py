from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pathlib import Path


class InstallationSource(StrEnum):
    """Independent, read-only source that identified an MT5 installation."""

    REGISTRY_UNINSTALL = "registry_uninstall"
    REGISTRY_APP_PATHS = "registry_app_paths"
    PROGRAM_FILES = "program_files"
    LOCAL_APP_DATA = "local_app_data"
    METAQUOTES_ORIGIN = "metaquotes_origin"


@dataclass(frozen=True, slots=True)
class TerminalInstallationCandidate:
    """A discovered terminal executable with merged source provenance."""

    executable_path: Path
    sources: frozenset[InstallationSource]


class TerminalInstallationDiscoveryPort(Protocol):
    """Discover existing MT5 x64 installations without launching or modifying them."""

    def discover_installations(self) -> tuple[TerminalInstallationCandidate, ...]:
        """Return deduplicated candidates; discovery does not establish executable trust."""
