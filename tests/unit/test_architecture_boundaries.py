from __future__ import annotations

import ast
from pathlib import Path

import pytest

_SOURCE_ROOT = Path(__file__).resolve().parents[2] / "src"
_PACKAGE_ROOT = _SOURCE_ROOT / "metatrader"

# Inner layers must not depend on outer implementation details.
_FORBIDDEN_IMPORTS_BY_LAYER: dict[str, tuple[str, ...]] = {
    "domain": ("metatrader.application", "metatrader.adapters"),
    "application": ("metatrader.adapters",),
}


def _python_files(layer: str) -> list[Path]:
    layer_root = _PACKAGE_ROOT / layer
    return sorted(layer_root.rglob("*.py"))


def _package_parts(path: Path) -> tuple[str, ...]:
    relative_parts = path.relative_to(_SOURCE_ROOT).with_suffix("").parts
    if relative_parts[-1] == "__init__":
        return relative_parts[:-1]
    return relative_parts[:-1]


def _imported_modules(path: Path) -> set[str]:
    """Return statically declared absolute module names, resolving relative imports."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    package_parts = _package_parts(path)
    imported: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
            continue

        if not isinstance(node, ast.ImportFrom):
            continue

        if node.level == 0:
            if node.module:
                imported.add(node.module)
            continue

        parent_length = len(package_parts) - (node.level - 1)
        if parent_length < 0:
            raise AssertionError(f"Invalid relative import in {path}: level={node.level}")

        resolved_parts = package_parts[:parent_length]
        if node.module:
            resolved_parts += tuple(node.module.split("."))
            imported.add(".".join(resolved_parts))
        else:
            for alias in node.names:
                if alias.name != "*":
                    imported.add(".".join((*resolved_parts, alias.name)))
            if not node.names:
                imported.add(".".join(resolved_parts))

    return imported


def _matches_prefix(module: str, prefix: str) -> bool:
    return module == prefix or module.startswith(f"{prefix}.")


@pytest.mark.parametrize("layer", ("domain", "application", "adapters"))
def test_architecture_layer_exists(layer: str) -> None:
    assert (_PACKAGE_ROOT / layer).is_dir()


@pytest.mark.parametrize("layer", tuple(_FORBIDDEN_IMPORTS_BY_LAYER))
def test_inner_layers_do_not_import_outer_layers(layer: str) -> None:
    forbidden_prefixes = _FORBIDDEN_IMPORTS_BY_LAYER[layer]

    for path in _python_files(layer):
        for imported_module in _imported_modules(path):
            assert not any(
                _matches_prefix(imported_module, prefix)
                for prefix in forbidden_prefixes
            ), (
                f"{path.relative_to(_SOURCE_ROOT.parent)} imports "
                f"{imported_module!r}; {layer!r} must not depend on "
                f"{', '.join(forbidden_prefixes)}."
            )


def test_application_ports_remain_independent_of_metatrader_adapters() -> None:
    ports_root = _PACKAGE_ROOT / "application" / "ports"
    for path in sorted(ports_root.rglob("*.py")):
        for imported_module in _imported_modules(path):
            assert not _matches_prefix(imported_module, "metatrader.adapters"), (
                f"{path.relative_to(_SOURCE_ROOT.parent)} imports "
                f"{imported_module!r}; application ports must not depend on adapters."
            )
