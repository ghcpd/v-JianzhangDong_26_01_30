#!/usr/bin/env python3
"""
Automated test script for Issue #364 - Invalid ruff rule "U" in pyproject.toml
This script validates whether the fix for the non-existent "U" rule has been properly applied.

Usage:
    python auto_test.py case_after   # Should pass - no vulnerabilities
    python auto_test.py case_before  # Should detect the "U" rule issue
"""

import sys
import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Any


class RuffConfigValidator:
    """Validator for ruff configuration in pyproject.toml"""
    
    # Known invalid/non-existent ruff rule prefixes
    INVALID_RULES = ["U"]
    
    # All valid ruff rule prefixes (as of ruff version 0.1.0+)
    VALID_RULES = {
        "A", "ANN", "ARG", "ASYNC", "B", "BLE", "C4", "C90", "COM", "CPY",
        "D", "DJ", "DTZ", "E", "EM", "ERA", "EXE", "F", "FA", "FBT", "FIX",
        "FLY", "FURB", "G", "I", "ICN", "INP", "INT", "ISC", "LOG", "N",
        "NPY", "PD", "PERF", "PGH", "PIE", "PL", "PT", "PTH", "PYI", "Q",
        "RET", "RSE", "RUF", "S", "SIM", "SLF", "SLOT", "T10", "T20", "TC",
        "TCH", "TD", "TID", "TRY", "UP", "W", "YTT"
    }
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.pyproject_path = self.project_path / "pyproject.toml"
        self.vulnerabilities = []
        
    def validate(self) -> Dict[str, Any]:
        """Run validation and return results"""
        if not self.pyproject_path.exists():
            return self._create_error_report("pyproject.toml not found")
        
        # Check for invalid rules in configuration
        self._check_invalid_rules()
        
        # Remove duplicate vulnerabilities
        self._deduplicate_vulnerabilities()
        
        return self._generate_report()
    
    def _check_invalid_rules(self):
        """Check for invalid rule prefixes in pyproject.toml"""
        with open(self.pyproject_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Find line numbers for the file
        lines = content.split('\n')
        
        # Parse the select list - handle both old and new ruff config formats
        # Old format: lint.select = [...]
        # New format: [tool.ruff.lint] select = [...]
        
        select_pattern = r'(?:lint\.)?select\s*=\s*\[(.*?)\]'
        match = re.search(select_pattern, content, re.DOTALL)
        
        if not match:
            return
        
        select_content = match.group(1)
        
        # Extract all rule prefixes
        rules = re.findall(r'"([A-Z0-9]+)"', select_content)
        
        # Find invalid rules
        for rule in rules:
            if rule in self.INVALID_RULES:
                # Find the line number where this rule appears
                line_num = self._find_rule_line_number(lines, rule)
                
                self.vulnerabilities.append({
                    "rule": rule,
                    "line_number": line_num,
                    "reason": f'Rule prefix "{rule}" does not exist in ruff',
                    "original_content": self._get_select_block(lines),
                    "fix": f'Remove "{rule}" from the lint.select list'
                })
    
    def _find_rule_line_number(self, lines: List[str], rule: str) -> int:
        """Find the line number where a specific rule appears"""
        for i, line in enumerate(lines, 1):
            if f'"{rule}"' in line:
                return i
        return 0
    
    def _get_select_block(self, lines: List[str]) -> str:
        """Extract the select block from pyproject.toml"""
        in_select = False
        select_lines = []
        
        for line in lines:
            if 'select' in line and '=' in line:
                in_select = True
            if in_select:
                select_lines.append(line.strip())
                if ']' in line:
                    break
        
        return ' '.join(select_lines)
    
    def _deduplicate_vulnerabilities(self):
        """Remove duplicate vulnerabilities based on rule and line number"""
        seen = set()
        unique_vulns = []
        
        for vuln in self.vulnerabilities:
            key = (vuln['rule'], vuln['line_number'])
            if key not in seen:
                seen.add(key)
                unique_vulns.append(vuln)
        
        self.vulnerabilities = unique_vulns
    
    def _generate_report(self) -> Dict[str, Any]:
        """Generate the final report in the required JSON format"""
        # Categorize vulnerabilities by severity
        # For this issue, invalid configuration is HIGH severity
        severity_map = {
            "critical": 0,
            "high": len([v for v in self.vulnerabilities if 'does not exist' in v['reason']]),
            "medium": 0,
            "low": len([v for v in self.vulnerabilities if 'does not exist' not in v['reason']])
        }
        
        details = []
        for idx, vuln in enumerate(self.vulnerabilities, 1):
            # Create the expected fix
            original = vuln.get('original_content', '')
            updated = original.replace(f'"{vuln["rule"]}"', '').replace(', ,', ',').replace('[ ,', '[').replace(', ]', ']')
            updated = re.sub(r',\s*,', ',', updated)  # Clean up double commas
            
            details.append({
                "id": idx,
                "file": "pyproject.toml",
                "line_numbers": [vuln["line_number"]] if vuln["line_number"] > 0 else [],
                "original": original[:200],  # Truncate for readability
                "updated": updated[:200],
                "fix_explanation": f"{vuln['reason']}. {vuln['fix']}"
            })
        
        return {
            "summary": {
                "total_vulnerabilities": len(self.vulnerabilities),
                "critical": severity_map["critical"],
                "high": severity_map["high"],
                "medium": severity_map["medium"],
                "low": severity_map["low"]
            },
            "details": details
        }
    
    def _create_error_report(self, error_msg: str) -> Dict[str, Any]:
        """Create an error report"""
        return {
            "summary": {
                "total_vulnerabilities": 1,
                "critical": 1,
                "high": 0,
                "medium": 0,
                "low": 0
            },
            "details": [{
                "id": 1,
                "file": "pyproject.toml",
                "line_numbers": [],
                "original": "",
                "updated": "",
                "fix_explanation": error_msg
            }]
        }


def main():
    if len(sys.argv) != 2:
        print("Usage: python auto_test.py <case_after|case_before>")
        sys.exit(1)
    
    project_path = sys.argv[1]
    
    if not Path(project_path).exists():
        print(f"Error: Path '{project_path}' does not exist")
        sys.exit(1)
    
    print(f"Validating ruff configuration in: {project_path}")
    print("=" * 60)
    
    # Run validation
    validator = RuffConfigValidator(project_path)
    report = validator.validate()
    
    # Save report
    report_path = Path("report.json")
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    summary = report['summary']
    print(f"\nValidation Results:")
    print(f"  Total vulnerabilities: {summary['total_vulnerabilities']}")
    print(f"  Critical: {summary['critical']}")
    print(f"  High: {summary['high']}")
    print(f"  Medium: {summary['medium']}")
    print(f"  Low: {summary['low']}")
    
    if summary['total_vulnerabilities'] > 0:
        print(f"\n❌ FAILED - Found {summary['total_vulnerabilities']} issue(s)")
        print(f"\nDetails:")
        for detail in report['details']:
            print(f"  - {detail['fix_explanation']}")
            if detail['line_numbers']:
                print(f"    Line(s): {detail['line_numbers']}")
        print(f"\nReport saved to: {report_path.absolute()}")
        sys.exit(1)
    else:
        print(f"\n✅ PASSED - No issues found")
        print(f"Report saved to: {report_path.absolute()}")
        sys.exit(0)


if __name__ == "__main__":
    main()
