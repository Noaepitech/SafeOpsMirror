"""Check that every accepted finding is documented (SAF-38, SAF-13).

Usage: check_ignore_entries.py [ROOT]

The rule of SECURITY.md, section 4.3: a finding is never hidden silently. Each
entry of an ignore file, and each inline suppression in the code, must carry:
  - the date it was accepted ("Accepted YYYY-MM-DD"),
  - a link to the Findings Triage Log (an id "F-000"),
  - a review date that has not passed ("Review YYYY-MM-DD", or "exp:" for Trivy).
.trivyignore entries must also point to the security debt register ("D-000").

Standard library only, no network. Exit code 1 if an entry is missing something.
"""

import datetime
import re
import sys
from pathlib import Path

TRIAGE = re.compile(r"\bF-\d{3}\b")
DEBT = re.compile(r"\bD-\d{3}\b")
ACCEPTED = re.compile(r"\bAccepted (\d{4}-\d{2}-\d{2})\b")
REVIEW = re.compile(r"\bReview(?: by)? (\d{4}-\d{2}-\d{2})\b")
EXPIRY = re.compile(r"\bexp:(\d{4}-\d{2}-\d{2})\b")
# Inline suppressions of the tools of the pipeline. Built in pieces so that this
# file does not match its own patterns.
INLINE = re.compile("|".join(["betterleaks" + ":allow", "gitleaks" + ":allow", r"#\s*no" + "qa", r"#\s*no" + "sec",
                              "hadolint " + "ignore", "trivy" + ":ignore"]))
SOURCES = ("*.py", "Dockerfile")
SKIP_DIRS = (".git", ".github", ".venv", "venv", "node_modules", "__pycache__", "reports")


def today():
    return datetime.date.today()


def parse(value):
    return datetime.date.fromisoformat(value)


def preceding_block(lines, index):
    """Return the comment lines directly above an entry, up to a blank line."""
    block = []
    i = index - 1
    while i >= 0 and lines[i].lstrip().startswith("#"):
        block.append(lines[i])
        i -= 1
    return " ".join(reversed(block))


def check_ignore_file(path, needs_debt, errors):
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        where = f"{path.name} line {index + 1} ({line.strip()[:60]})"
        block = preceding_block(lines, index)
        if not ACCEPTED.search(block):
            errors.append(f"{where}: no 'Accepted YYYY-MM-DD' in the comment above")
        if not TRIAGE.search(block):
            errors.append(f"{where}: no triage entry (F-000) in the comment above")
        if needs_debt and not DEBT.search(block):
            errors.append(f"{where}: no debt register entry (D-000) in the comment above")
        expiry = EXPIRY.search(line)
        review = REVIEW.search(block)
        date = expiry or review
        if date is None:
            errors.append(f"{where}: no review date ('exp:' on the line or 'Review YYYY-MM-DD' above)")
        elif parse(date.group(1)) < today():
            errors.append(f"{where}: the review date {date.group(1)} has passed, review the entry")


def source_files(root):
    """Yield the Python files and Dockerfiles of the repository, skipping tool folders."""
    for pattern in SOURCES:
        for path in sorted(root.rglob(pattern)):
            if not any(part in SKIP_DIRS for part in path.relative_to(root).parts):
                yield path


def check_inline(root, errors):
    for path in source_files(root):
        name = path.relative_to(root).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if not INLINE.search(line):
                continue
            where = f"{name} line {index + 1}"
            block = " ".join(lines[max(0, index - 3): index + 1])
            if not TRIAGE.search(block):
                errors.append(f"{where}: inline suppression without a triage entry (F-000) in the 3 lines above")
            review = REVIEW.search(block)
            if review is None:
                errors.append(f"{where}: inline suppression without 'Review by YYYY-MM-DD'")
            elif parse(review.group(1)) < today():
                errors.append(f"{where}: the review date {review.group(1)} has passed, review the suppression")


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    errors = []
    for name, needs_debt in ((".trivyignore", True), (".betterleaksignore", False)):
        path = root / name
        if path.exists():
            check_ignore_file(path, needs_debt, errors)
    check_inline(root, errors)
    if errors:
        for error in errors:
            print(f"::error::{error}")
        print(f"{len(errors)} problem(s) in the accepted findings.")
        return 1
    print("Every accepted finding has a date, a triage entry and a review date.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
