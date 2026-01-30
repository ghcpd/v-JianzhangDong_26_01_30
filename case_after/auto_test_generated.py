"""Auto-generated verification script for ruff config migration.

This script validates that:
- `pyproject.toml` uses the modern `[tool.ruff.lint]` table for `select`/`ignore`.
- No unknown `"U"` rule is present in the selection list.
- Legacy `lint.select`/`lint.ignore` keys are not present under `[tool.ruff]`.
- Existing settings (line-length, target-version, isort, mccabe, per-file-ignores) remain intact.
- `ruff check` parses the configuration without errors.

It writes a PASS/FAIL summary to `logs/test_run.log` and exits with code 0 on pass, 1 on failure.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# Optional TOML parser import (supports py<3.11 via tomli)
try:  # noqa: SIM105
    import tomllib as _toml  # type: ignore[attr-defined]
except ModuleNotFoundError:  # pragma: no cover
    try:
        import tomli as _toml  # type: ignore
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError("tomllib/tomli not available to parse pyproject.toml") from exc

ROOT = Path(__file__).resolve().parent
PYPROJECT = ROOT / "pyproject.toml"
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "test_run.log"

EXPECTED_LINE_LENGTH = 142
EXPECTED_TARGET_VERSION = "py39"
EXPECTED_SELECT = [
    "B",
    "C4",
    "C9",
    "E",
    "F",
    "I",
    "PL",
    "S",
    "SIM",
    "W",
    "YTT",
]
EXPECTED_IGNORE = ["B904", "C408", "PLW2901", "SIM105", "SIM108"]
EXPECTED_ISORT_FIRST_PARTY = ["fake_useragent"]
EXPECTED_MCCABE_MAX_COMPLEXITY = 13
EXPECTED_PER_FILE_IGNORES = {
    "src/fake_useragent/__init__.py": ["F401"],
    "tests/*": ["S", "SIM"],
}


def load_toml(path: Path) -> Dict[str, Any]:
    """Load TOML using stdlib tomllib (py3.11+) with a fallback to tomli."""
    with path.open("rb") as fh:
        return _toml.load(fh)  # type: ignore[misc]


def assert_condition(condition: bool, message: str, errors: List[str]) -> None:
    if not condition:
        errors.append(message)


def run_ruff_check(root: Path, pyproject: Path) -> tuple[int, str, str]:
    """Run `ruff check` to ensure the config parses correctly.

    Uses `--exit-zero` so lint violations don't fail the run, but config errors will.
    Returns (exit_code, stdout, stderr).
    """
    cmd = [
        "ruff",
        "check",
        str(root),
        "--config",
        str(pyproject),
        "--exit-zero",  # noqa: S603 - controlled input
        "--output-format",
        "json",
    ]
    try:
        proc = subprocess.run(  # noqa: S603 - controlled, static command list
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError as exc:
        return 127, "", f"ruff not found: {exc}"


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    errors: List[str] = []
    config = load_toml(PYPROJECT)

    # Navigate config structure safely
    tool_cfg = config.get("tool", {}) if isinstance(config, dict) else {}
    ruff_cfg = tool_cfg.get("ruff", {}) if isinstance(tool_cfg, dict) else {}

    # Validate top-level ruff settings
    assert_condition("line-length" in ruff_cfg, "[tool.ruff] must define line-length", errors)
    assert_condition(
        ruff_cfg.get("line-length") == EXPECTED_LINE_LENGTH,
        f"line-length must remain {EXPECTED_LINE_LENGTH}",
        errors,
    )
    assert_condition("target-version" in ruff_cfg, "[tool.ruff] must define target-version", errors)
    assert_condition(
        ruff_cfg.get("target-version") == EXPECTED_TARGET_VERSION,
        f"target-version must remain '{EXPECTED_TARGET_VERSION}'",
        errors,
    )

    # Ensure modern lint table exists
    lint_cfg = ruff_cfg.get("lint", {}) if isinstance(ruff_cfg, dict) else {}
    assert_condition(isinstance(lint_cfg, dict), "[tool.ruff.lint] table must exist", errors)

    # Ensure legacy keys are not lingering under [tool.ruff]
    legacy_keys_present = any(key.startswith("lint.") for key in ruff_cfg) if isinstance(ruff_cfg, dict) else False
    assert_condition(
        not legacy_keys_present,
        "Legacy keys like lint.select/ignore should not be under [tool.ruff]",
        errors,
    )

    # Check select list contents
    select_list = lint_cfg.get("select", []) if isinstance(lint_cfg, dict) else []
    assert_condition(
        select_list == EXPECTED_SELECT,
        f"select list mismatch; expected {EXPECTED_SELECT}, got {select_list}",
        errors,
    )
    assert_condition("U" not in select_list, 'Unknown rule prefix "U" must not be present in select list', errors)

    # Check ignore list contents
    ignore_list = lint_cfg.get("ignore", []) if isinstance(lint_cfg, dict) else []
    assert_condition(
        ignore_list == EXPECTED_IGNORE,
        f"ignore list mismatch; expected {EXPECTED_IGNORE}, got {ignore_list}",
        errors,
    )

    # Check nested lint configs
    isort_cfg = lint_cfg.get("isort", {}) if isinstance(lint_cfg, dict) else {}
    assert_condition(
        isort_cfg.get("known-first-party") == EXPECTED_ISORT_FIRST_PARTY,
        f"isort known-first-party must remain {EXPECTED_ISORT_FIRST_PARTY}",
        errors,
    )

    mccabe_cfg = lint_cfg.get("mccabe", {}) if isinstance(lint_cfg, dict) else {}
    assert_condition(
        mccabe_cfg.get("max-complexity") == EXPECTED_MCCABE_MAX_COMPLEXITY,
        f"mccabe max-complexity must remain {EXPECTED_MCCABE_MAX_COMPLEXITY}",
        errors,
    )

    per_file_ignores = lint_cfg.get("per-file-ignores", {}) if isinstance(lint_cfg, dict) else {}
    for path_key, expected_rules in EXPECTED_PER_FILE_IGNORES.items():
        actual_rules = per_file_ignores.get(path_key)
        assert_condition(
            actual_rules == expected_rules,
            f"per-file ignore for {path_key} must remain {expected_rules}, got {actual_rules}",
            errors,
        )

    # Run ruff to ensure config parses
    exit_code, stdout, stderr = run_ruff_check(ROOT, PYPROJECT)
    assert_condition(
        exit_code == 0,
        f"ruff check failed to parse config (exit {exit_code}): {stderr.strip()}",
        errors,
    )

    # Compose log entry
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    status = "PASS" if not errors else "FAIL"
    summary = {
        "timestamp": now,
        "status": status,
        "error_count": len(errors),
        "errors": errors,
        "ruff_check_output": json.loads(stdout) if stdout.strip().startswith("[") else stdout,
    }

    LOG_FILE.write_text(json.dumps(summary, indent=2))

    # Also echo to stdout for convenience
    print(json.dumps(summary, indent=2))

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
