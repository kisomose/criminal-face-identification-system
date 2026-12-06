"""
AST-based static verification script guaranteeing that NO Python file in the
project uses f-string syntax (ast.JoinedStr).
"""

import ast
import os
import sys


def scan_project_for_fstrings(root_dir):
    violations = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [
            d for d in dirnames if d not in (".git", "__pycache__", ".pytest_cache", "venv")
        ]
        for fname in filenames:
            if not fname.endswith(".py"):
                continue
            fpath = os.path.join(dirpath, fname)
            with open(fpath, "r", encoding="utf-8") as handle:
                source = handle.read()
            tree = ast.parse(source, filename=fpath)
            for node in ast.walk(tree):
                if isinstance(node, ast.JoinedStr):
                    violations.append((fpath, getattr(node, "lineno", 0)))
    return violations


def main():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    violations = scan_project_for_fstrings(project_root)
    if violations:
        print("FAIL: Found f-string usage in the following locations:")
        for fpath, lineno in violations:
            print("  - {0}:{1}".format(fpath, lineno))
        return 1
    print("PASS: Verified 0 f-strings across all Python source files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
