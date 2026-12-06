#!/usr/bin/env python3
"""Find likely plaintext credentials without echoing them.

The scanner reports file, line, and pattern name only. It never prints the
matched value, so its own output is safe to paste into a handoff.

Usage: scripts/scan-secrets.py [--root DIR] [--forbid-file KEY=VALUE-file]
Exit 0 when nothing is found, 1 when any possible secret is found, 2 for a missing root or
forbid file. A path that matches a token pattern or contains a forbid-file value is shown as <redacted path>,
so a short forbid-file value such as 1 hides most paths.

Limits: checks 8 built-in token regexes on unquoted or quoted lines (Context7, GitHub,
OpenAI `sk-` style, AWS AKIA/ASIA, Google AIza, Slack, private key headers, and bearer
values containing a digit), quoted assignments to password, passwd, secret, token, or
api_key with 12 or more characters, and literal values from `--forbid-file`. Reads
UTF-8 text under 5 MB and skips `.git`, common caches, and binary/media suffixes. It
misses Git history, unquoted KEY=value assignments, UTF-16 or >5 MB files, skipped
suffixes, values containing placeholder markers (such as example, dummy, or xxx), and
unlisted formats such as Stripe `sk_live_` keys, Hugging Face `hf_` tokens, Telegram
bot tokens, JWTs, database URLs with embedded passwords, and generic high-entropy strings.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Most token prefixes may follow an underscore, as in TOKEN_ghp_..., so they use an
# alphanumeric lookbehind instead of a word boundary. openai-key also refuses an underscore,
# because names such as my_config_sk-... are common in ordinary code.
TOKEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("context7-key", re.compile(r"ctx7sk-[0-9a-fA-F-]{16,}")),
    ("github-token", re.compile(r"(?<![A-Za-z0-9])(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("openai-key", re.compile(r"(?<![A-Za-z0-9_])sk-[A-Za-z0-9_-]{20,}")),
    ("aws-access-key", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("google-api-key", re.compile(r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{30,}")),
    ("slack-token", re.compile(r"(?<![A-Za-z0-9])(?:xox[baprs]-[A-Za-z0-9-]{10,}|xapp-\d-[A-Z0-9]+-\d+-[a-f0-9]{16,})")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----")),
    # A bearer value counts only when it holds a digit, so prose such as "bearer authentication" passes.
    ("bearer-token", re.compile(r"(?i)bearer\s+(?=[A-Za-z._-]*\d)[A-Za-z0-9._-]{24,}")),
]

ASSIGNMENT_PATTERN = re.compile(
    r"""(?ix)
    (?:["']?(?:password|passwd|secret|token|api[_-]?key)["']?\s*[:=]\s*)
    (["'])(?P<value>[^"'\n]{12,})\1
    """
)

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", ".mypy_cache", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".so", ".dylib", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".sqlite", ".db"}


def is_placeholder(value: str) -> bool:
    lowered = value.lower()
    markers = (
        "${",
        "{{",
        "example",
        "changeme",
        "change-me",
        "placeholder",
        "your-",
        "your_",
        "redacted",
        "dummy",
        "xxx",
        "$(",
        "`",
    )
    if value.startswith("<") and value.endswith(">"):
        return True
    return any(marker in lowered for marker in markers)


def load_env_values(path: Path | None) -> dict[str, str]:
    values: dict[str, str] = {}
    if path is None or not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'\"")
        if key and value and not is_placeholder(value):
            values[key] = value
    return values


def iter_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            if path.stat().st_size > 5 * 1024 * 1024:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue
        yield path, data.decode("utf-8", errors="ignore")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--forbid-file",
        type=Path,
        help="Fail if any non-placeholder value from this KEY=VALUE file appears in the tree.",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        print(f"FAIL: root is not a directory: {args.root}", file=sys.stderr)
        return 2
    if args.forbid_file is not None and not args.forbid_file.is_file():
        print(f"FAIL: forbid file not found: {args.forbid_file}", file=sys.stderr)
        return 2
    forbidden = load_env_values(args.forbid_file)
    hits: list[tuple[Path, int, str]] = []
    scanned = 0

    for path, text in iter_files(root):
        scanned += 1
        for line_number, line in enumerate(text.splitlines(), start=1):
            for name, pattern in TOKEN_PATTERNS:
                if pattern.search(line):
                    hits.append((path, line_number, name))
            for match in ASSIGNMENT_PATTERN.finditer(line):
                if not is_placeholder(match.group("value")):
                    hits.append((path, line_number, "literal-secret"))
            for key, value in forbidden.items():
                if value and value in line:
                    hits.append((path, line_number, f"forbidden-value:{key}"))

    for path, line_number, name in hits:
        try:
            display = path.relative_to(root).as_posix()
        except ValueError:
            display = path.as_posix()
        if any(pattern.search(display) for _, pattern in TOKEN_PATTERNS) or any(
            value in display for value in forbidden.values()
        ):
            display = "<redacted path>"
        print(f"{display}:{line_number}: {name}")

    if hits:
        print(f"FAIL: {len(hits)} possible secret(s) in {scanned} file(s).", file=sys.stderr)
        return 1

    print(f"OK: no plaintext secrets in {scanned} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
