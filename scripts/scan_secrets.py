"""Find (and optionally redact) API keys and tokens in text files.

Looks for Groq (gsk_), Google (AIza), Anthropic (sk-ant-) and GitHub (ghp_,
github_pat_) keys, plus any other long random-looking key: 32+ characters of
[A-Za-z0-9_-] mixing upper case, lower case and digits, with high entropy.
Hex strings (hashes, UUIDs) and identifiers built from words are not flagged.
Prints the number of matches per file, showing only the first 6 characters.

usage: python3 scripts/scan_secrets.py [--redact] <file-or-dir> ...
  --redact   replace each match with [REDACTED] in place
"""

import math
import re
import sys
from collections import Counter
from pathlib import Path

NAMED = [
    ("groq gsk_", re.compile(r"gsk_[A-Za-z0-9]{20,}")),
    ("google AIza", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("anthropic sk-ant-", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("github ghp_", re.compile(r"ghp_[A-Za-z0-9]{30,}")),
    ("github github_pat_", re.compile(r"github_pat_[A-Za-z0-9_]{22,}")),
]
TOKEN = re.compile(r"(?<![A-Za-z0-9_\-])[A-Za-z0-9_\-]{32,}(?![A-Za-z0-9_\-])")
REDACTED = "[REDACTED]"
SKIP_DIRS = {".git", "jobs", ".venv", "__pycache__"}


def entropy(text):
    size = len(text)
    return -sum(n / size * math.log2(n / size) for n in Counter(text).values())


def looks_random(token):
    if re.fullmatch(r"[0-9a-fA-F\-]+", token):
        return False
    words = [part for part in re.split(r"[-_]", token) if re.fullmatch(r"[A-Za-z]{3,}", part)]
    if len(words) >= 2 or entropy(token) < 4.0:
        return False
    return all(re.search(cls, token) for cls in ("[A-Z]", "[a-z]", "[0-9]"))


def scan(text):
    """Return (redacted text, Counter of labels, list of matches)."""
    counts, found = Counter(), []
    for label, pattern in NAMED:
        for match in pattern.findall(text):
            counts[label] += 1
            found.append(match)
        text = pattern.sub(REDACTED, text)

    def generic(match):
        token = match.group()
        if not looks_random(token):
            return token
        counts["long random key"] += 1
        found.append(token)
        return REDACTED

    return TOKEN.sub(generic, text), counts, found


def files_under(paths):
    for root in map(Path, paths):
        if root.is_file():
            yield root
            continue
        for path in sorted(root.rglob("*")):
            if path.is_file() and not SKIP_DIRS & set(path.relative_to(root).parts):
                yield path


def main(argv):
    redact = "--redact" in argv
    paths = [arg for arg in argv if arg != "--redact"]
    if not paths:
        sys.exit(__doc__)
    total = 0
    for path in files_under(paths):
        try:
            original = path.read_text()
        except UnicodeDecodeError:
            continue
        text, counts, found = scan(original)
        total += len(found)
        print(f"{path}: {len(found)}" + (f" {dict(counts)}" if found else ""))
        for match in found:
            print(f"    {match[:6]}… (length {len(match)})")
        if redact and text != original:
            path.write_text(text)
    print(f"total: {total}" + (" (redacted)" if redact and total else ""))
    return 1 if total and not redact else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
