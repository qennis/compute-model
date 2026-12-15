"""Secret scan: are any of the API keys in .env present in the working tree or anywhere in the git object database?

Reads the key values from .env (never prints them), then searches every file in the working tree (except .env, .git and
virtual environments) and every blob and commit in the git object database, reachable or not. Also flags generic key-like
patterns in tracked files. Prints only file paths and object ids. Exit status 1 if a key value is found; generic patterns are warnings unless --strict.

Usage: python -m pipeline.audit.secret_scan [--history]
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP = {".git", ".venv", ".venv-uv", "__pycache__", ".pytest_cache", ".snakemake", ".mypy_cache", ".ruff_cache", ".hypothesis", "node_modules"}
PATTERNS = {
    "subscription-key": re.compile(rb"subscription-key=[A-Za-z0-9]{16,}"),
    "api_key literal": re.compile(rb"(?i)api[_-]?key[\"']?\s*[:=]\s*[\"'][A-Za-z0-9]{16,}[\"']"),
    "key= in URL": re.compile(rb"[?&]key=(?=[A-Za-z0-9]*[A-Za-z])(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{20,}"),
    "AWS key": re.compile(rb"AKIA[0-9A-Z]{16}"),
    "OpenAI/Anthropic-style key": re.compile(rb"\bsk-(?:ant-api\d\d-|proj-)?(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{20,}"),
    "GitHub token": re.compile(rb"gh[pousr]_[A-Za-z0-9]{30,}"),
}


def keys() -> dict[str, bytes]:
    """The non-empty values in .env, by key name (the values to search for)."""
    f = ROOT / ".env"
    out = {}
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if v.strip():
                    out[k.strip()] = v.strip().encode()
    return out


def scan_tree(vals: dict[str, bytes]) -> list[str]:
    """Files in the working tree (outside the skipped directories) that contain a .env value or a key-like pattern."""
    hits = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            p = Path(dirpath, fn)
            if p == ROOT / ".env":
                continue
            try:
                data = p.read_bytes()
            except OSError:
                continue
            for name, v in vals.items():
                if v in data:
                    hits.append(f"working tree: {p.relative_to(ROOT)} contains {name}")
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
    for rel in filter(None, tracked):
        p = ROOT / rel
        if p.is_file() and p.stat().st_size < 50_000_000:
            data = p.read_bytes()
            for name, rx in PATTERNS.items():
                if rx.search(data):
                    hits.append(f"WARNING tracked file: {rel} matches the pattern '{name}' (check by hand)")
    return hits


def scan_history(vals: dict[str, bytes]) -> list[str]:
    """Git blobs and commits (reachable or not) that contain a .env value or a key-like pattern."""
    objs = subprocess.run(
        ["git", "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split("\n")
    shas = [line.split()[0] for line in objs if line and line.split()[1] in ("blob", "commit")]
    p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    hits = []
    assert p.stdin and p.stdout
    for sha in shas:
        p.stdin.write((sha + "\n").encode())
        p.stdin.flush()
        size = int(p.stdout.readline().split()[2])
        data = p.stdout.read(size)
        p.stdout.read(1)
        for name, v in vals.items():
            if v in data:
                hits.append(f"git object {sha[:12]} contains {name}")
    p.stdin.close()
    p.wait()
    n_commits = sum(1 for line in objs if line.endswith(" commit"))
    print(f"history: {len(shas) - n_commits} blobs and {n_commits} commits scanned")
    return hits


def main() -> None:
    """Run the scan and exit non-zero on any finding."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", action="store_true", help="also scan every object in the git database")
    ap.add_argument("--strict", action="store_true", help="fail on generic key-like patterns too")
    args = ap.parse_args()
    vals = keys()
    hits = scan_tree(vals) + (scan_history(vals) if args.history else [])
    print(f"secret scan: {len(vals)} key values from .env; {len(hits)} finding(s)")
    for h in hits:
        print("  " + h)
    errors = [h for h in hits if not h.startswith("WARNING") or args.strict]
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
