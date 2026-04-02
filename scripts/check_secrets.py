#!/usr/bin/env python3
"""
Check for hardcoded secrets in the codebase.
This script scans for potential API keys, passwords, and other secrets that should not be committed.
"""

import os
import re
import sys
from pathlib import Path


def check_for_hardcoded_secrets(root_dir: str = ".") -> int:
    """Check for hardcoded secrets in the codebase."""
    errors = []

    # Patterns to detect potential secrets
    secret_patterns = [
        # API keys (common formats)
        r'(?i)(api[_-]?key|apikey)\s*[=:]\s*["\']([a-zA-Z0-9_-]{20,})["\']',
        r'(?i)(secret[_-]?key|secretkey)\s*[=:]\s*["\']([a-zA-Z0-9_-]{20,})["\']',
        r'(?i)(access[_-]?token|accesstoken)\s*[=:]\s*["\']([a-zA-Z0-9_-]{20,})["\']',
        # Generic long alphanumeric strings that might be keys
        r'(?i)(password|passwd|pwd)\s*[=:]\s*["\']([^"\']{8,})["\']',
        # AWS access keys
        r'AKIA[0-9A-Z]{16}',
        # OpenAI API keys
        r'sk-[a-zA-Z0-9]{48}',
        # Generic base64-like strings
        r'[A-Za-z0-9+/]{40,}={0,2}',
    ]

    # Files to exclude
    exclude_patterns = [
        '.env',
        '.env.local',
        '.env.*',
        '*.log',
        '*.pyc',
        '__pycache__/',
        '.git/',
        'node_modules/',
        'logs/',
        'tmp/',
        'usr/',
        'tests/',
        'docs/',
        'docker/',
    ]

    def should_exclude(path: Path) -> bool:
        """Check if path should be excluded."""
        path_str = str(path)
        for pattern in exclude_patterns:
            if pattern in path_str or path_str.endswith(pattern.rstrip('/')):
                return True
        return False

    def scan_file(file_path: Path) -> None:
        """Scan a single file for secrets."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')

                for line_no, line in enumerate(lines, 1):
                    for pattern in secret_patterns:
                        matches = re.finditer(pattern, line)
                        for match in matches:
                            # Skip if it's in a comment or test
                            if '#' in line[:match.start()] or 'test' in str(file_path).lower():
                                continue
                            errors.append(f"{file_path}:{line_no}: Potential secret found: {match.group()}")

        except Exception as e:
            print(f"Warning: Could not read {file_path}: {e}", file=sys.stderr)

    # Walk through all files
    root_path = Path(root_dir)
    for file_path in root_path.rglob('*'):
        if file_path.is_file() and not should_exclude(file_path):
            # Only check text files
            try:
                with open(file_path, 'rb') as f:
                    if b'\0' in f.read(1024):  # Binary file
                        continue
            except:
                continue

            scan_file(file_path)

    # Report errors
    if errors:
        print("❌ Found potential hardcoded secrets:", file=sys.stderr)
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    else:
        print("✅ No hardcoded secrets found.")
        return 0


if __name__ == "__main__":
    root_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    sys.exit(check_for_hardcoded_secrets(root_dir))