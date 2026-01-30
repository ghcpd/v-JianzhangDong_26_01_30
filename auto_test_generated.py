from __future__ import annotations

import sys
from pathlib import Path

try:  # Python 3.11+
    import tomllib  # type: ignore[attr-defined]
except ModuleNotFoundError:  # pragma: no cover - fallback for older interpreters
    import tomli as tomllib  # type: ignore[no-redef]  # noqa: F401


ROOT = Path(__file__).resolve().parent
CASE_AFTER = ROOT / "case_after"
PYPROJECT = CASE_AFTER / "pyproject.toml"
LOG_PATH = ROOT / "logs" / "test_run.log"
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


def log_result(status: str, summary: str, failures: list[str]) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{status}: {summary}"]
    if failures:
        lines.extend(f" - {failure}" for failure in failures)
    LOG_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    if not PYPROJECT.exists():
        failures.append("Missing case_after/pyproject.toml")
        log_result("FAIL", "Verification failed", failures)
        return 1

    text = PYPROJECT.read_text(encoding="utf-8")
    data = tomllib.loads(text)

    if "[tool.ruff.lint]" not in text:
        failures.append("[tool.ruff.lint] section not found")
    if "lint.select" in text:
        failures.append("Legacy lint.select key still present")

    try:
        ruff = data["tool"]["ruff"]
        lint = ruff["lint"]
    except KeyError as exc:
        failures.append(f"Missing expected ruff config key: {exc}")
        log_result("FAIL", "Verification failed", failures)
        return 1

    if ruff.get("line-length") != 142:
        failures.append("line-length changed from 142")
    if ruff.get("target-version") != "py39":
        failures.append("target-version changed from py39")

    select = lint.get("select")
    if select != EXPECTED_SELECT:
        failures.append(
            f"select mismatch: expected {EXPECTED_SELECT}, found {select}"
        )

    ignore = lint.get("ignore")
    if ignore != EXPECTED_IGNORE:
        failures.append(
            f"ignore mismatch: expected {EXPECTED_IGNORE}, found {ignore}"
        )

    if select and "U" in select:
        failures.append("Invalid rule 'U' still present in select list")

    status = "PASS" if not failures else "FAIL"
    summary = (
        "Ruff config updated to new lint section without invalid rules"
        if status == "PASS"
        else "Verification failed"
    )
    log_result(status, summary, failures)
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
