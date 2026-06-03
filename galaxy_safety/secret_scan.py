from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

DEFAULT_EXCLUDES = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
}

BINARY_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".sqlite",
    ".db",
}

PATTERNS = {
    "private_key": re.compile(r"BEGIN (RSA|OPENSSH|EC|DSA|PRIVATE) KEY"),
    "github_token": re.compile(r"\b(ghp|github_pat)_[A-Za-z0-9_]{20,}\b"),
    "openai_like_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "bearer_token": re.compile(r"Authorization\s*[:=]\s*[\"']?Bearer\s+[A-Za-z0-9._~+/-]{16,}", re.I),
    "password_assignment": re.compile(r"\b(pass(word)?|secret|token|api[_-]?key)\b\s*[:=]", re.I),
    "absolute_user_path": re.compile(r"/Users/[A-Za-z0-9_.-]+/"),
}

@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    preview: str


def should_skip(path: Path) -> bool:
    if any(part in DEFAULT_EXCLUDES for part in path.parts):
        return True
    if path.suffix.lower() in BINARY_SUFFIXES:
        return True
    return False


def iter_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file() and not should_skip(path):
            yield path


def redact(line: str) -> str:
    text = line.strip()
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._~+/-]+", r"\1[REDACTED]", text, flags=re.I)
    text = re.sub(r"(ghp|github_pat)_[A-Za-z0-9_]+", "[REDACTED_GITHUB_TOKEN]", text)
    text = re.sub(r"sk-[A-Za-z0-9_-]+", "[REDACTED_API_KEY]", text)
    if len(text) > 140:
        text = text[:137] + "..."
    return text


def scan_file(path: Path, root: Path) -> list[Finding]:
    findings: list[Finding] = []
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return findings

    rel = str(path.relative_to(root))
    for line_no, line in enumerate(content.splitlines(), start=1):
        for kind, pattern in PATTERNS.items():
            if pattern.search(line):
                findings.append(Finding(rel, line_no, kind, redact(line)))
    return findings


def scan(root: Path) -> list[Finding]:
    root = root.resolve()
    findings: list[Finding] = []
    for path in iter_files(root):
        findings.extend(scan_file(path, root))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan a public candidate repository for obvious secret/path leaks.")
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    args = parser.parse_args(argv)

    root = Path(args.root)
    findings = scan(root)

    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        if findings:
            for item in findings:
                print(f"{item.path}:{item.line}: {item.kind}: {item.preview}")
        else:
            print("No obvious secret/path leaks found.")

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
