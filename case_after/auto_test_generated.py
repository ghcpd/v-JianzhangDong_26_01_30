import os
import sys
import re
from pathlib import Path
from typing import List, Tuple, Optional


def load_toml(path: Path):
    try:
        import tomllib
        with path.open("rb") as f:
            return tomllib.load(f)
    except ImportError:
        try:
            import tomli
            with path.open("rb") as f:
                return tomli.load(f)
        except ImportError:
            return None


def check_with_data(data) -> List[Tuple[bool, str]]:
    checks = []
    try:
        tool = data.get("tool", {})
        ruff = tool.get("ruff", {})
        lint = ruff.get("lint", {})

        checks.append(("lint" in ruff, "[tool.ruff.lint] section present"))
        checks.append((isinstance(lint.get("select"), list), "lint.select list present"))
        checks.append(("U" not in (lint.get("select") or []), '"U" not in lint.select'))
        checks.append((isinstance(lint.get("ignore"), list), "lint.ignore present"))
        # Ensure top-level ruff settings preserved
        checks.append((str(ruff.get("line-length")) == "142", "line-length remains 142"))
        checks.append((str(ruff.get("target-version")) == "py39", "target-version remains py39"))
        # Ensure sub-sections exist
        checks.append(("isort" in lint, "[tool.ruff.lint.isort] present"))
        checks.append(("mccabe" in lint, "[tool.ruff.lint.mccabe] present"))
        checks.append(("per-file-ignores" in lint, "[tool.ruff.lint.per-file-ignores] present"))
        return [(ok, msg) for ok, msg in checks]
    except Exception as exc:  # pragma: no cover
        return [(False, f"Exception during data checks: {exc}")]


def parse_select_block(text: str) -> Optional[List[str]]:
    # Naive extraction of select block under [tool.ruff.lint]
    m = re.search(r"\[tool\.ruff\.lint\](.*?)\n\[", text, flags=re.S)
    block = m.group(1) if m else text  # If no next section, consider until end
    m2 = re.search(r"select\s*=\s*\[(.*?)\]", block, flags=re.S)
    if not m2:
        return None
    content = m2.group(1)
    return re.findall(r"\"([^\"]+)\"", content)


def check_with_text(text: str) -> List[Tuple[bool, str]]:
    checks = []
    checks.append(("[tool.ruff.lint]" in text, "[tool.ruff.lint] section present"))
    checks.append(("lint.select" not in text, "No legacy lint.select key present"))
    checks.append(("lint.ignore" not in text or "[tool.ruff.lint]" in text, "No legacy lint.ignore key present at [tool.ruff]"))
    checks.append(("[tool.ruff]" in text, "[tool.ruff] section present"))
    checks.append((re.search(r"line-length\s*=\s*142", text) is not None, "line-length remains 142"))
    checks.append((re.search(r"target-version\s*=\s*\"py39\"", text) is not None, "target-version remains py39"))
    # Sub-sections
    checks.append(("[tool.ruff.lint.isort]" in text, "[tool.ruff.lint.isort] present"))
    checks.append(("[tool.ruff.lint.mccabe]" in text, "[tool.ruff.lint.mccabe] present"))
    checks.append(("[tool.ruff.lint.per-file-ignores]" in text, "[tool.ruff.lint.per-file-ignores] present"))
    select_items = parse_select_block(text)
    if select_items is None:
        checks.append((False, "Failed to parse select block"))
    else:
        checks.append(("U" not in select_items, '"U" not in lint.select'))
    return checks


def write_log(lines: List[str], success: bool):
    logs_dir = Path(__file__).resolve().parent / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / "test_run.log"
    contents = ["PASS" if success else "FAIL"] + lines
    log_path.write_text("\n".join(contents), encoding="utf-8")
    return log_path


def main() -> int:
    root = Path(__file__).resolve().parent
    pyproject = root / "pyproject.toml"
    if not pyproject.exists():
        log_path = write_log(["pyproject.toml not found"], success=False)
        print(f"FAIL: pyproject.toml not found (see {log_path})")
        return 1

    text = pyproject.read_text(encoding="utf-8")

    data = load_toml(pyproject)
    checks: List[Tuple[bool, str]] = []

    if data is not None:
        checks = check_with_data(data)
    else:
        checks = check_with_text(text)

    # Always run text-based checks for redundancy
    checks_text = check_with_text(text)
    # Merge results, deduplicate messages keeping worst status if duplicates
    merged = {}
    for ok, msg in checks + checks_text:
        merged[msg] = merged.get(msg, True) and ok

    lines = []
    success = True
    for msg, ok in merged.items():
        mark = "OK" if ok else "FAIL"
        lines.append(f"[{mark}] {msg}")
        if not ok:
            success = False

    log_path = write_log(lines, success)
    summary = "PASS" if success else "FAIL"
    print(f"{summary}: Ruff config validation complete (see {log_path})")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
