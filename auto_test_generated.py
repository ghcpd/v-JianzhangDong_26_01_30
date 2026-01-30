"""
Automated test to verify the ruff configuration fixes in case_after.

This test verifies:
1. The "U" rule has been removed from the ruff select list
2. The config has been updated to the newer [tool.ruff.lint] format
3. All other rules and configurations are preserved
4. The pyproject.toml is valid TOML syntax
"""

import os
import sys
import tomllib
from pathlib import Path


def create_logs_directory():
    """Create the logs directory if it doesn't exist."""
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    return logs_dir


def load_toml_file(filepath):
    """Load and parse a TOML file."""
    try:
        with open(filepath, "rb") as f:
            return tomllib.load(f)
    except Exception as e:
        return None, str(e)


def verify_u_rule_removed(after_config):
    """Verify that the 'U' rule has been removed from the select list."""
    try:
        select_rules = after_config["tool"]["ruff"]["lint"]["select"]
        if "U" in select_rules:
            return False, "FAIL: 'U' rule is still present in the select list"
        return True, "PASS: 'U' rule has been successfully removed"
    except KeyError as e:
        return False, f"FAIL: Could not access lint.select configuration: {e}"


def verify_new_config_format(after_config):
    """Verify that the config uses the newer [tool.ruff.lint] format."""
    try:
        # Check that [tool.ruff.lint] section exists
        if "lint" not in after_config["tool"]["ruff"]:
            return False, "FAIL: [tool.ruff.lint] section not found"
        
        lint_section = after_config["tool"]["ruff"]["lint"]
        
        # Check that select and ignore are under [tool.ruff.lint]
        if "select" not in lint_section:
            return False, "FAIL: 'select' not found under [tool.ruff.lint]"
        if "ignore" not in lint_section:
            return False, "FAIL: 'ignore' not found under [tool.ruff.lint]"
        
        # Also verify the actual file syntax by reading the raw TOML text
        after_file = Path("case_after/pyproject.toml")
        with open(after_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check that we have the new format [tool.ruff.lint] section header
        if "[tool.ruff.lint]" not in content:
            return False, "FAIL: [tool.ruff.lint] section header not found in file"
        
        # Check that we don't have the old dotted key format
        if "lint.select" in content or "lint.ignore" in content:
            return False, "FAIL: Old dotted key format (lint.select/lint.ignore) still present"
        
        return True, "PASS: Config uses the newer [tool.ruff.lint] format"
    except Exception as e:
        return False, f"FAIL: Error checking config format: {e}"


def verify_rules_preserved(before_config, after_config):
    """Verify that all other rules (except 'U') are preserved."""
    try:
        # Both before and after have nested structure when parsed by tomllib
        # The difference is in the TOML file syntax, not the parsed structure
        before_select = before_config["tool"]["ruff"]["lint"]["select"]
        after_select = after_config["tool"]["ruff"]["lint"]["select"]
        
        # Expected rules are all from before except "U"
        expected_rules = [rule for rule in before_select if rule != "U"]
        
        # Check if all expected rules are in after_select
        if set(expected_rules) != set(after_select):
            missing = set(expected_rules) - set(after_select)
            extra = set(after_select) - set(expected_rules)
            msg = []
            if missing:
                msg.append(f"Missing rules: {missing}")
            if extra:
                msg.append(f"Extra rules: {extra}")
            return False, f"FAIL: Rules not preserved correctly. {'; '.join(msg)}"
        
        return True, f"PASS: All {len(expected_rules)} rules (except 'U') preserved correctly"
    except Exception as e:
        return False, f"FAIL: Error verifying preserved rules: {e}"


def verify_ignore_list_preserved(before_config, after_config):
    """Verify that the ignore list is preserved."""
    try:
        # Both before and after have nested structure when parsed by tomllib
        before_ignore = before_config["tool"]["ruff"]["lint"]["ignore"]
        after_ignore = after_config["tool"]["ruff"]["lint"]["ignore"]
        
        if set(before_ignore) != set(after_ignore):
            return False, f"FAIL: Ignore list not preserved. Before: {before_ignore}, After: {after_ignore}"
        
        return True, f"PASS: Ignore list preserved ({len(after_ignore)} rules)"
    except Exception as e:
        return False, f"FAIL: Error verifying ignore list: {e}"


def verify_other_settings_preserved(before_config, after_config):
    """Verify that other settings like line-length and target-version are preserved."""
    try:
        before_ruff = before_config["tool"]["ruff"]
        after_ruff = after_config["tool"]["ruff"]
        
        # Check line-length
        if before_ruff.get("line-length") != after_ruff.get("line-length"):
            return False, f"FAIL: line-length not preserved"
        
        # Check target-version
        if before_ruff.get("target-version") != after_ruff.get("target-version"):
            return False, f"FAIL: target-version not preserved"
        
        return True, "PASS: Other settings (line-length, target-version) preserved"
    except Exception as e:
        return False, f"FAIL: Error verifying other settings: {e}"


def verify_toml_validity(filepath):
    """Verify that the TOML file is valid."""
    config = load_toml_file(filepath)
    if isinstance(config, tuple):
        return False, f"FAIL: Invalid TOML syntax: {config[1]}"
    return True, "PASS: TOML file is valid"


def run_all_tests():
    """Run all verification tests."""
    logs_dir = create_logs_directory()
    log_file = logs_dir / "test_run.log"
    
    results = []
    all_passed = True
    
    # Define file paths
    before_file = Path("case_before/pyproject.toml")
    after_file = Path("case_after/pyproject.toml")
    
    results.append("=" * 80)
    results.append("RUFF CONFIGURATION FIX VERIFICATION TEST")
    results.append("=" * 80)
    results.append("")
    
    # Check if files exist
    if not before_file.exists():
        results.append(f"ERROR: {before_file} not found")
        all_passed = False
    if not after_file.exists():
        results.append(f"ERROR: {after_file} not found")
        all_passed = False
    
    if not all_passed:
        results.append("\nOVERALL RESULT: FAIL (files not found)")
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("\n".join(results))
        return False
    
    # Load TOML files
    results.append("Loading TOML files...")
    before_config = load_toml_file(before_file)
    after_config = load_toml_file(after_file)
    
    if isinstance(before_config, tuple):
        results.append(f"ERROR: Failed to parse {before_file}: {before_config[1]}")
        all_passed = False
    if isinstance(after_config, tuple):
        results.append(f"ERROR: Failed to parse {after_file}: {after_config[1]}")
        all_passed = False
    
    if not all_passed:
        results.append("\nOVERALL RESULT: FAIL (TOML parsing errors)")
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("\n".join(results))
        return False
    
    results.append("TOML files loaded successfully")
    results.append("")
    
    # Run verification tests
    tests = [
        ("TOML Validity", lambda: verify_toml_validity(after_file)),
        ("'U' Rule Removed", lambda: verify_u_rule_removed(after_config)),
        ("New Config Format", lambda: verify_new_config_format(after_config)),
        ("Rules Preserved", lambda: verify_rules_preserved(before_config, after_config)),
        ("Ignore List Preserved", lambda: verify_ignore_list_preserved(before_config, after_config)),
        ("Other Settings Preserved", lambda: verify_other_settings_preserved(before_config, after_config)),
    ]
    
    results.append("Running verification tests:")
    results.append("-" * 80)
    
    for test_name, test_func in tests:
        try:
            passed, message = test_func()
            results.append(f"\n{test_name}:")
            results.append(f"  {message}")
            if not passed:
                all_passed = False
        except Exception as e:
            results.append(f"\n{test_name}:")
            results.append(f"  FAIL: Unexpected error: {e}")
            all_passed = False
    
    results.append("")
    results.append("=" * 80)
    
    if all_passed:
        results.append("OVERALL RESULT: ✓ PASS")
        results.append("All modifications have been correctly applied!")
    else:
        results.append("OVERALL RESULT: ✗ FAIL")
        results.append("Some tests failed. Please review the results above.")
    
    results.append("=" * 80)
    
    # Write results to log file
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("\n".join(results))
    
    # Print results to console
    print("\n".join(results))
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
