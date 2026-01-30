"""
Auto-generated verification script for ruff config fix.

This script validates that `case_after/pyproject.toml`:
- Uses the new `[tool.ruff.lint]` section (no legacy `lint.select` under `[tool.ruff]`).
- Does not include the nonexistent "U" rule prefix in `select`.
- Preserves other expected settings (line-length, target-version, ignore rules, etc.).
- Loads cleanly by invoking `ruff check --exit-zero` (to validate config parsing without failing on lint violations).

It writes a concise pass/fail summary to `logs/test_run.log` and exits with status 0 on pass, 1 on fail.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore


def _load_toml(path: Path) -> dict:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def _assert(condition: bool, message: str, failures: list[str]):
    if not condition:
        failures.append(message)


def verify_config(pyproject: Path) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if not pyproject.exists():
        failures.append(f"Missing pyproject.toml at {pyproject}")
        return False, failures

    data = _load_toml(pyproject)
    tool = data.get("tool", {})
    ruff_cfg = tool.get("ruff") if isinstance(tool, dict) else None
    _assert(isinstance(ruff_cfg, dict), "[tool.ruff] section missing or invalid", failures)

    if isinstance(ruff_cfg, dict):
        # Legacy keys should not be present at this level
        legacy_keys = [k for k in ruff_cfg.keys() if k.startswith("lint.")]
        _assert(not legacy_keys, f"Found legacy lint.* keys under [tool.ruff]: {legacy_keys}", failures)
        _assert(ruff_cfg.get("line-length") == 142, "Expected line-length = 142", failures)
        _assert(ruff_cfg.get("target-version") == "py39", "Expected target-version = 'py39'", failures)

    lint_cfg = tool.get("ruff", {}).get("lint") if isinstance(tool, dict) else None
    _assert(isinstance(lint_cfg, dict), "[tool.ruff.lint] section missing or invalid", failures)

    if isinstance(lint_cfg, dict):
        select = lint_cfg.get("select")
        ignore = lint_cfg.get("ignore")
        _assert(isinstance(select, list), "[tool.ruff.lint].select must be a list", failures)
        _assert(isinstance(ignore, list), "[tool.ruff.lint].ignore must be a list", failures)
        if isinstance(select, list):
            # Must not include nonexistent "U" rule prefix
            _assert("U" not in select, 'select should not contain "U"', failures)
            # Ensure key rule families are preserved
            expected_prefixes = {"B", "C4", "C9", "E", "F", "I", "PL", "S", "SIM", "W", "YTT"}
            _assert(set(select) == expected_prefixes, f"select mismatch: expected {sorted(expected_prefixes)}, got {sorted(select)}", failures)
        if isinstance(ignore, list):
            expected_ignore = {"B904", "C408", "PLW2901", "SIM105", "SIM108"}
            _assert(set(ignore) == expected_ignore, f"ignore mismatch: expected {sorted(expected_ignore)}, got {sorted(ignore)}", failures)

    # Subsections
    isort_cfg = tool.get("ruff", {}).get("lint", {}).get("isort") if isinstance(tool, dict) else None
    _assert(isinstance(isort_cfg, dict), "[tool.ruff.lint.isort] missing or invalid", failures)
    if isinstance(isort_cfg, dict):
        kfp = isort_cfg.get("known-first-party")
        _assert(isinstance(kfp, list) and "fake_useragent" in kfp, "known-first-party should include 'fake_useragent'", failures)

    mccabe_cfg = tool.get("ruff", {}).get("lint", {}).get("mccabe") if isinstance(tool, dict) else None
    _assert(isinstance(mccabe_cfg, dict), "[tool.ruff.lint.mccabe] missing or invalid", failures)
    if isinstance(mccabe_cfg, dict):
        _assert(mccabe_cfg.get("max-complexity") == 13, "Expected max-complexity = 13", failures)

    per_file_ignores = tool.get("ruff", {}).get("lint", {}).get("per-file-ignores") if isinstance(tool, dict) else None
    _assert(isinstance(per_file_ignores, dict), "[tool.ruff.lint.per-file-ignores] missing or invalid", failures)
    if isinstance(per_file_ignores, dict):
        _assert(per_file_ignores.get("src/fake_useragent/__init__.py") == ["F401"], "per-file-ignores for __init__.py should be ['F401']", failures)
        _assert(per_file_ignores.get("tests/*") == ["S", "SIM"], "per-file-ignores for tests/* should be ['S', 'SIM']", failures)

    # Ensure raw file does not contain legacy "lint.select" under [tool.ruff]
    raw_text = pyproject.read_text(encoding="utf-8")
    _assert("lint.select" not in raw_text.split("[tool.ruff]")[1].split("[", 1)[0], "Found legacy lint.select under [tool.ruff]", failures)

    return len(failures) == 0, failures


def run_ruff_check(project_root: Path, pyproject: Path, failures: list[str]):
    """Validate ruff can parse the config by running `ruff check --exit-zero`.

    `--exit-zero` ensures lint violations don't fail the test; config errors still cause non-zero exit.
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--config", str(pyproject), "--exit-zero", "--quiet"],
            cwd=project_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError:
        failures.append("`ruff` is not installed in the current environment (python -m ruff not found)")
        return

    if proc.returncode != 0:
        failures.append(
            "`ruff check` failed to parse or run with the provided config. "
            f"Return code: {proc.returncode}. stderr: {proc.stderr.strip()}"
        )


def write_log(log_path: Path, passed: bool, failures: list[str]):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    summary_lines = [
        f"timestamp: {timestamp}",
        f"status: {'PASS' if passed else 'FAIL'}",
    ]
    if failures:
        summary_lines.append("failures:")
        summary_lines.extend(f"- {msg}" for msg in failures)
    else:
        summary_lines.append("details: All checks passed.")
    log_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")


def main() -> int:
    project_root = Path(__file__).resolve().parent
    pyproject = project_root / "pyproject.toml"
    passed, failures = verify_config(pyproject)
    # Only attempt ruff invocation if structural checks passed so far
    if passed:
        run_ruff_check(project_root, pyproject, failures)
        passed = len(failures) == 0
    write_log(project_root / "logs" / "test_run.log", passed, failures)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
