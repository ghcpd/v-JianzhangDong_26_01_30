from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


def _write_log(lines: list[str]) -> None:
    logs_dir = Path("logs")
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "test_run.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run(cmd: list[str], *, cwd: Path | None = None) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=False,
    )
    return proc.returncode, proc.stdout


def _extract_table_section(toml_text: str, header: str) -> str | None:
    # Very small TOML "parser" adequate for these checks.
    # Returns the raw text block of a table, excluding nested tables.
    pattern = re.compile(rf"^\[{re.escape(header)}\]\s*$", re.MULTILINE)
    match = pattern.search(toml_text)
    if not match:
        return None

    start = match.end()
    rest = toml_text[start:]

    # Stop at the next table header.
    next_header = re.search(r"^\[.+?\]\s*$", rest, flags=re.MULTILINE)
    end = next_header.start() if next_header else len(rest)
    return rest[:end]


def main() -> int:
    root = Path(__file__).resolve().parent
    before = root / "case_before" / "pyproject.toml"
    after = root / "case_after" / "pyproject.toml"

    log: list[str] = []
    failures: list[str] = []

    if not before.exists():
        failures.append(f"Missing expected file: {before}")
    if not after.exists():
        failures.append(f"Missing expected file: {after}")

    if failures:
        log.extend(["FAIL", *failures])
        _write_log(log)
        return 1

    before_text = before.read_text(encoding="utf-8")
    after_text = after.read_text(encoding="utf-8")

    # 1) case_before should still contain the problematic 'U' line (we didn't modify it).
    if '"U"' not in before_text:
        failures.append("Expected case_before/pyproject.toml to still contain 'U' (ensures we did not modify case_before).")

    # 2) case_after must NOT contain the invalid 'U' rule.
    if re.search(r"\b\"U\"\b", after_text):
        failures.append("case_after/pyproject.toml still contains invalid rule 'U'.")

    # 3) New config format: no 'lint.select' or 'lint.ignore' under [tool.ruff]
    tool_ruff_block = _extract_table_section(after_text, "tool.ruff")
    if tool_ruff_block is None:
        failures.append("case_after/pyproject.toml missing [tool.ruff] table.")
    else:
        if re.search(r"^\s*lint\.select\s*=", tool_ruff_block, flags=re.MULTILINE):
            failures.append("case_after/pyproject.toml still uses deprecated [tool.ruff] lint.select format.")
        if re.search(r"^\s*lint\.ignore\s*=", tool_ruff_block, flags=re.MULTILINE):
            failures.append("case_after/pyproject.toml still uses deprecated [tool.ruff] lint.ignore format.")

    lint_block = _extract_table_section(after_text, "tool.ruff.lint")
    if lint_block is None:
        failures.append("case_after/pyproject.toml missing [tool.ruff.lint] table.")
    else:
        if not re.search(r"^\s*select\s*=", lint_block, flags=re.MULTILINE):
            failures.append("case_after/pyproject.toml [tool.ruff.lint] missing select.")
        if not re.search(r"^\s*ignore\s*=", lint_block, flags=re.MULTILINE):
            failures.append("case_after/pyproject.toml [tool.ruff.lint] missing ignore.")

    # 4) Run ruff check using case_after config.
    # We specifically want to ensure the config is accepted by ruff (no unknown rule prefixes like "U").
    # The repository may still contain lint findings under the selected rules, so we use --exit-zero.
    ruff_cmd = [
        sys.executable,
        "-m",
        "ruff",
        "check",
        "--exit-zero",
        "--config",
        str(after),
        str(root / "case_after" / "src"),
        str(root / "case_after" / "tests"),
    ]

    code, out = _run(ruff_cmd, cwd=root)
    log.append("Ruff command: " + " ".join(ruff_cmd))
    log.append("Ruff exit code: " + str(code))
    log.append("Ruff output:\n" + out.rstrip())

    # With --exit-zero we expect a zero exit code unless something went wrong
    # (e.g., config parsing error, invalid options, internal error).
    if code != 0:
        failures.append("ruff invocation failed (non-zero exit), likely due to config/parsing/runtime error.")

    lowered = out.lower()
    config_error_markers = [
        "unknown rule prefix",
        "unknown rule selector",
        "failed to parse",
        "error:",
        "invalid value",
        "toml",
    ]
    if any(marker in lowered for marker in config_error_markers):
        # Avoid false positives from normal lint output by keying on the known ruff config error text.
        if "unknown rule prefix" in lowered or "unknown rule selector" in lowered or "failed to parse" in lowered:
            failures.append("ruff reported a configuration/parsing error (e.g., unknown rule prefix/selector).")

    if failures:
        log.insert(0, "FAIL")
        log.extend(["", "Summary:"])
        log.extend([f"- {msg}" for msg in failures])
        _write_log(log)
        return 1

    log.insert(0, "PASS")
    log.append("")
    log.append("Summary:")
    log.append("- case_after ruff config uses [tool.ruff.lint] with select/ignore")
    log.append("- invalid 'U' rule removed")
    log.append("- ruff check runs successfully")
    _write_log(log)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
