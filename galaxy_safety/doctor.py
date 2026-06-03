from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

RECOMMENDED_DIRS = [
    "00_System",
    "01_Raw",
    "02_Wiki",
    "03_Inbox",
    "04_Archive",
]

REQUIRED_PUBLIC_FILES = [
    "README.md",
    "pyproject.toml",
    ".gitignore",
]


def check(condition: bool, label: str, detail: str = "", *, required: bool = True) -> bool:
    if condition:
        status = "ok"
    elif required:
        status = "fail"
    else:
        status = "warn"
    suffix = f" - {detail}" if detail else ""
    print(f"[{status}] {label}{suffix}")
    return condition or not required


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local checks for an Obsidian Galaxy style workspace.")
    parser.add_argument("--root", default=".", help="Repository or workspace root to inspect.")
    parser.add_argument("--strict-layout", action="store_true", help="Require recommended private vault directories to exist.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    ok = True

    ok &= check(root.exists(), "root exists", str(root))
    ok &= check(shutil.which("python3") is not None, "python3 available", sys.version.split()[0])

    for rel in REQUIRED_PUBLIC_FILES:
        ok &= check((root / rel).exists(), f"required public file: {rel}")

    for rel in RECOMMENDED_DIRS:
        exists = (root / rel).exists()
        if args.strict_layout:
            ok &= check(exists, f"recommended vault directory: {rel}")
        else:
            check(exists, f"recommended vault directory: {rel}", "optional in public repos", required=False)

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
