from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT_FILE = ROOT / "pyproject.toml"
LOCK_FILE = ROOT / "uv.lock"
WORKFLOW_FILE = ROOT / ".github" / "workflows" / "unit-tests.yml"


def _project_config() -> dict[str, object]:
    with PROJECT_FILE.open("rb") as stream:
        return tomllib.load(stream)


def test_python_floor_and_runtime_dependency_boundary() -> None:
    project = _project_config()["project"]
    assert isinstance(project, dict)
    assert project["requires-python"] == ">=3.13"
    assert project["dependencies"] == []


def test_supported_python_series_are_explicit() -> None:
    project = _project_config()["project"]
    assert isinstance(project, dict)
    classifiers = project["classifiers"]
    assert isinstance(classifiers, list)
    assert {
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
    }.issubset(classifiers)


def test_mypy_strict_mode_is_enabled() -> None:
    mypy = _project_config()["tool"]["mypy"]
    assert mypy["strict"] is True
    assert mypy["python_version"] == "3.13"


def test_required_ruff_rule_groups_are_enabled() -> None:
    ruff = _project_config()["tool"]["ruff"]["lint"]
    required = {"E", "W", "F", "I", "B", "C4", "UP", "ARG", "SIM", "TCH", "S", "RUF"}
    assert required.issubset(set(ruff["select"]))


def test_branch_coverage_is_a_hundred_percent_gate() -> None:
    tool = _project_config()["tool"]
    assert tool["coverage"]["run"]["branch"] is True
    assert tool["coverage"]["report"]["fail_under"] == 100


def test_windows_ci_covers_all_required_python_series() -> None:
    workflow = WORKFLOW_FILE.read_text(encoding="utf-8")
    assert "runs-on: windows-latest" in workflow
    assert 'python-version: ["3.13", "3.14", "3.15", "3.16.0a3"]' in workflow
    assert "uv python install 3.16.0a3" in workflow
    assert "uv python find 3.16.0a3" in workflow
    assert "Core tests on Python 3.16 prerelease" in workflow
    expected_pytest_command = (
        'uv run --no-project --python "$env:PYTHON_EXE" '
        '--with "pytest==9.2.0" --with "pytest-cov==7.1.0" pytest'
    )
    assert expected_pytest_command in workflow
    assert 'uv sync --locked --python "$env:PYTHON_EXE" --extra desktop --group dev' in workflow
    assert "PYTHON_EXE=$python" in workflow


def test_ci_runs_security_and_distribution_checks() -> None:
    workflow = WORKFLOW_FILE.read_text(encoding="utf-8")
    assert "pip-audit" in workflow
    assert "bandit -r src/metatrader" in workflow
    assert "uv build --no-build-isolation" in workflow


def test_committed_lock_uses_the_declared_python_floor() -> None:
    lock = LOCK_FILE.read_text(encoding="utf-8")
    assert 'requires-python = ">=3.13"' in lock
    assert "[[package]]" in lock


def test_desktop_dependencies_remain_explicitly_pinned() -> None:
    project = _project_config()["project"]
    assert isinstance(project, dict)
    assert project["optional-dependencies"]["desktop"] == [
        "mss==10.2.0",
        "opencv-python-headless==5.1.0.95",
        "pywinauto==0.6.9",
    ]
