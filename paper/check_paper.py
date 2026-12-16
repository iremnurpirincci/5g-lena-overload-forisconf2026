#!/usr/bin/env python3
"""ForisConf paper checker.

Checks a compiled PDF against the ForisConf format rules:
  * page count between MIN_PAGES and MAX_PAGES (references included)
  * A4 page size
  * every font embedded
  * no leftover template text

Needs pdfinfo, pdffonts and pdftotext (poppler-utils).

Usage:  python3 check_paper.py paper.pdf
"""
import re
import subprocess
import sys

# ---- Rules (organizers: change here for a new edition) ----
MIN_PAGES = 4
MAX_PAGES = 6
A4_PT = (595.28, 841.89)
TEMPLATE_PHRASES = [
    "Paper Title in Title Case",
    "Given Name Surname",
    "email address or ORCID",
    "Identify the funding agency here",
    "This document is the ForisConf model paper",
    "Remove all template text",
    "Example of a figure caption",
    "Delete this guidance text",
]


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    except FileNotFoundError:
        sys.exit(f"Missing tool: {cmd[0]}. Install poppler (brew install poppler / apt install poppler-utils).")
    except subprocess.CalledProcessError as e:
        sys.exit(f"{cmd[0]} failed: {e.stderr.strip()}")


def main(pdf):
    problems, notes = [], []

    info = run(["pdfinfo", pdf])
    pages = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    if not MIN_PAGES <= pages <= MAX_PAGES:
        problems.append(f"Page count is {pages}; it must be {MIN_PAGES}-{MAX_PAGES} pages including references.")
    else:
        notes.append(f"Page count {pages} (allowed {MIN_PAGES}-{MAX_PAGES}).")

    m = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts", info, re.M)
    w, h = float(m.group(1)), float(m.group(2))
    if abs(w - A4_PT[0]) > 2 or abs(h - A4_PT[1]) > 2:
        problems.append(f"Page size is {w:.0f} x {h:.0f} pt; it must be A4 (595 x 842 pt). Keep the a4paper option.")
    else:
        notes.append("Page size A4.")

    fonts = run(["pdffonts", pdf]).splitlines()[2:]
    # pdffonts columns end with: emb sub uni object-id generation
    fonts = [ln for ln in fonts if ln.strip()]
    not_embedded = [ln.split()[0] for ln in fonts if ln.split()[-5] != "yes"]
    if not_embedded:
        problems.append("Fonts not embedded: " + ", ".join(not_embedded))
    else:
        notes.append(f"All {len(fonts)} fonts embedded.")

    text = run(["pdftotext", "-layout", pdf, "-"])
    flat = re.sub(r"\s+", " ", text)
    left = [p for p in TEMPLATE_PHRASES if p.lower() in flat.lower()]
    if left:
        problems.append("Template text still present: " + "; ".join(f'"{p}"' for p in left))
    else:
        notes.append("No template text found.")

    for n in notes:
        print("  ok   " + n)
    for p in problems:
        print("  FAIL " + p)
    print("\nResult: " + ("PASS" if not problems else "FAIL"))
    return 0 if not problems else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
