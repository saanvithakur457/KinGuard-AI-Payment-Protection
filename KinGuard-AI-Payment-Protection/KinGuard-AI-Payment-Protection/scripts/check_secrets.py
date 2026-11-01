"""Fail the build if a real-looking secret is about to be committed.

Run:  python scripts/check_secrets.py
Also runs in CI (.github/workflows/ci.yml).
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "venv", ".venv", "__pycache__", "node_modules", ".pytest_cache"}
SKIP_FILES = {".env"}  # local file, gitignored; never scanned or committed
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".ico", ".db"}

PATTERNS = [
    ("Anthropic-style API key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("Generic sk- API key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("PayPal-style credential", re.compile(r"\b[AE][A-Za-z0-9_\-]{70,}\b")),
    ("Hard-coded secret assignment",
     re.compile(r"(CLIENT_SECRET|API_KEY|SECRET_KEY)\s*[=:]\s*['\"]?(?!your_|<|\$|os\.getenv|config\.)[A-Za-z0-9_\-]{24,}")),
]


def tracked_env_file() -> bool:
    try:
        out = subprocess.run(["git", "ls-files", ".env"], cwd=ROOT, capture_output=True, text=True, check=False)
        return out.stdout.strip() == ".env"
    except OSError:
        return False


def main() -> int:
    problems = []
    if tracked_env_file():
        problems.append(".env is tracked by git. Run: git rm --cached .env")

    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name in SKIP_FILES or os.path.splitext(name)[1].lower() in BINARY_EXT:
                continue
            path = os.path.join(folder, name)
            if os.path.abspath(path) == os.path.abspath(__file__):
                continue
            try:
                text = open(path, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for label, regex in PATTERNS:
                if regex.search(text):
                    problems.append(f"{os.path.relpath(path, ROOT)}: looks like a {label}")

    if problems:
        print("Possible secrets found:")
        for item in problems:
            print("  -", item)
        return 1
    print("No secrets found. Safe to commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
