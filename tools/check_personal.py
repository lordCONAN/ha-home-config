"""Refuse to publish personal details. Run before every push (the pre-push hook does).

Checks every file in the repo for:
  - any term in the private deny list (kept OUTSIDE the repo; path below),
  - e-mail addresses, private IP addresses and Nabu Casa URLs (built-in patterns),
  - a commit e-mail that isn't a GitHub noreply address.

Deny list path: $HOME_CONFIG_DENYLIST, or ../private/home-config-denylist.txt next to the repo.
Exit code 1 if anything is found.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
DENYLIST = Path(os.environ.get("HOME_CONFIG_DENYLIST", REPO.parent / "private" / "home-config-denylist.txt"))
SKIP_DIRS = {".git", "__pycache__"}
PATTERNS = {
    "e-mail address": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "private IP address": re.compile(r"\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3}\b"),
    "Nabu Casa URL": re.compile(r"[a-z0-9]{16,}\.ui\.nabu\.casa", re.IGNORECASE),
}
ALLOWED = [re.compile(r"noreply@[\w.]+"), re.compile(r"users\.noreply\.github\.com")]


def main() -> int:
    if not DENYLIST.is_file():
        print(f"Deny list not found: {DENYLIST}. Refusing to continue.")
        return 1
    terms = [
        t.strip().lower()
        for t in DENYLIST.read_text(encoding="utf-8").splitlines()
        if t.strip() and not t.lstrip().startswith("#")
    ]
    problems: list[str] = []
    for path in REPO.rglob("*"):
        if path.is_dir() or SKIP_DIRS & set(path.relative_to(REPO).parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(REPO)
        for n, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            for term in terms:
                if term in low:
                    problems.append(f"{rel}:{n}: deny-listed term")
            for what, pattern in PATTERNS.items():
                for match in pattern.finditer(line):
                    if not any(a.search(match.group(0)) for a in ALLOWED):
                        problems.append(f"{rel}:{n}: {what}")
    # Commit identity
    try:
        email = subprocess.run(
            ["git", "-C", str(REPO), "config", "user.email"], capture_output=True, text=True, check=False
        ).stdout.strip()
    except FileNotFoundError:
        email = ""
    if email and not email.endswith("users.noreply.github.com"):
        problems.append("git user.email for this repo is not a GitHub noreply address")
    if problems:
        print("Personal details found, not publishing:")
        print("\n".join(f"  {p}" for p in problems))
        return 1
    print("No personal details found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
