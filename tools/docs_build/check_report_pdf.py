"""Check the report PDF (used by make_report_pdf.py; also a command-line tool).

    python tools/docs_build/check_report_pdf.py toc    <pdf>               headings -> page numbers (JSON)
    python tools/docs_build/check_report_pdf.py check  <pdf> [--commit C]  code completeness, characters, privacy
    python tools/docs_build/check_report_pdf.py sheets <pdf> <out dir>     contact sheets of every page (12 per sheet)
    python tools/docs_build/check_report_pdf.py page   <pdf> <out.png> <n> one page at full size

`check` reads Appendices B and C back out of the PDF and compares them with `git show <commit>:<file>`:
every file present, numbered 1..N without gaps, and the same text (whitespace aside). It also looks
for replacement characters and for private text: the project's absolute path, the login name and
typical home-folder paths, in the text, the metadata, every object dictionary and the page streams.
Needs PyMuPDF (tools/docs_build/requirements.txt).
"""
import getpass
import json
import re
import subprocess
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent.parent
REPORT_COMMIT = "4200534"  # the source the report prints (v1.0.1: bc75e51's gameplay code, shorter comments)
HEADINGS = ["2. Explanation of how the code works", "3. Game description and design",
            "4. Program algorithm and flowchart", "5. Object-oriented design", "6. Testing methods and results",
            "7. Screenshots", "8. Final results and conclusion", "9. AI assistance disclosure", "10. References",
            "Appendix A — Complete class diagram", "Appendix B — Complete Python source code",
            "Appendix C — Supporting experiment code"]
FILES = ["main.py", "battle.py", "characters.py", "castle.py", "ai.py", "animation.py", "battle_feedback.py",
         "setup_choices.py", "match_log.py", "reflex_aim.py", "drawing.py", "sound.py", "tools/exp_balance.py"]
GUTTER = 98          # x (pt) left of which a number is a line number in the code gutter


def heading_pages(doc):
    """{heading: first page (1-based) where it is printed as a heading}; page 1 (the contents) is skipped."""
    found = {}
    for number, page in enumerate(doc, start=1):
        if number == 1:
            continue
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(span["text"] for span in line["spans"]).strip()
                size = max(span["size"] for span in line["spans"])
                for heading in HEADINGS:
                    if heading not in found and size >= 13 and text.startswith(heading):
                        found[heading] = number
    return found


def private_strings():
    """Text that must not appear in a published PDF: where this copy of the project lives, and who built it.
    Returns (bytes, ignore case) pairs."""
    secrets = [(b"Users\\", False), (b"Users/", False), (b"AppData", False), (b"/home/", False)]
    above = ROOT.parent.relative_to(ROOT.anchor).parts   # the folders above the project, e.g. a/b/c
    if above:
        secrets += [("\\".join(above).lower().encode("utf-8"), True), ("/".join(above).lower().encode("utf-8"), True)]
    try:
        user = getpass.getuser()
        if len(user) >= 3:
            secrets.append((user.encode("utf-8"), False))
    except Exception:
        pass
    return secrets


def check(pdf, commit=REPORT_COMMIT, quiet=False):
    """Return a list of problems (empty = OK) and print a table unless quiet."""
    say = (lambda *a: None) if quiet else print
    doc = pymupdf.open(pdf)
    found = heading_pages(doc)
    problems = [f"heading not found: {h}" for h in HEADINGS if h not in found]
    say("pages:", len(doc), "| headings found:", len(found), "of", len(HEADINGS))
    start = found.get("Appendix B — Complete Python source code", len(doc))
    sections, current = [], None                       # [file, line numbers, words]
    for number in range(start, len(doc) + 1):
        page = doc[number - 1]
        heading = re.search(r"^[BC]\.\d+ (\S+) \((\d+) lines\)", page.get_text(), re.M)
        if heading and heading.group(1) in FILES:
            current = [heading.group(1), [], []]
            sections.append(current)
        if current is None:
            continue
        rows = {}
        for x0, y0, x1, y1, word, *_ in page.get_text("words"):
            if y0 < 40 or y1 > page.rect.height - 50:  # the footer and anything near the edge
                continue
            rows.setdefault(round(y0, 1), []).append((x0, x1, word))
        numbered = [y for y in rows if sorted(rows[y])[0][1] < GUTTER and sorted(rows[y])[0][2].isdigit()]
        top = min(numbered) if numbered else page.rect.height
        for y in sorted(rows):
            if y < top - 0.5:                          # the file's heading above the code
                continue
            row = sorted(rows[y])
            if row[0][1] < GUTTER and row[0][2].isdigit():
                current[1].append(int(row[0][2]))
                row = row[1:]
            current[2].extend(word for _, _, word in row)
    say(f"{'file':24} {'lines':>6} {'numbered':>9} {'text matches':>13}")
    for name in FILES:
        source = subprocess.run(["git", "show", f"{commit}:{name}"], cwd=ROOT, check=True,
                                capture_output=True).stdout.decode("utf-8")
        lines = len(source.splitlines())
        match = [s for s in sections if s[0] == name]
        if not match:
            problems.append(f"{name}: not found in the PDF")
            say(f"{name:24} {lines:>6} {'-':>9} {'MISSING':>13}")
            continue
        _, numbers, words = match[0]
        printed = re.sub(r"\s+", "", "".join(words))
        expected = re.sub(r"\s+", "", source)
        same = expected in printed
        in_order = numbers == list(range(1, lines + 1))
        say(f"{name:24} {lines:>6} {('ok' if in_order else 'WRONG'):>9} {('same' if same else 'DIFFERENT'):>13}")
        if not in_order:
            problems.append(f"{name}: line numbers {numbers[:3]}...{numbers[-3:]} (count {len(numbers)})")
        if not same:
            index = next((i for i, (a, b) in enumerate(zip(printed, expected)) if a != b), 0)
            problems.append(f"{name}: text differs near {expected[max(0, index - 30):index + 30]!r}")
    text = "".join(page.get_text() for page in doc)
    missing_chars = "�" in text
    if missing_chars:
        problems.append("replacement characters in the text")
    places = [text.encode("utf-8"), json.dumps(doc.metadata).encode("utf-8")]
    content = {xref for page in doc for xref in page.get_contents()}
    for xref in range(1, doc.xref_length()):
        places.append(doc.xref_object(xref, compressed=False).encode("latin-1", "replace"))
        if xref in content:
            places.append(doc.xref_stream(xref) or b"")
    for page in doc:
        places += [(link.get("uri") or "").encode("utf-8") for link in page.get_links()]
    lowered = [place.lower() for place in places]
    leaks = [s.decode("utf-8", "replace") for s, fold in private_strings()
             if any(s in place for place in (lowered if fold else places))]
    if leaks:
        problems.append(f"private text found: {leaks}")
    say("missing characters:", "FOUND" if missing_chars else "none", "| private text:", leaks or "none")
    say("RESULT:", "OK" if not problems else "PROBLEMS")
    for problem in problems:
        say(" -", problem)
    return problems


def sheets(pdf, out, dpi=40):
    doc = pymupdf.open(pdf)
    images = [page.get_pixmap(dpi=dpi) for page in doc]
    w, h = images[0].width, images[0].height
    per, cols = 12, 4
    for start in range(0, len(images), per):
        chunk = images[start:start + per]
        rows = (len(chunk) + cols - 1) // cols
        sheet = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, cols * (w + 10), rows * (h + 10)), False)
        sheet.clear_with(170)
        for i, pix in enumerate(chunk):
            pix.set_origin((i % cols) * (w + 10) + 5, (i // cols) * (h + 10) + 5)
            sheet.copy(pix, pix.irect)
        name = Path(out) / f"sheet_{start + 1:03d}-{start + len(chunk):03d}.png"
        sheet.save(str(name))
        print(name)


def main(argv):
    command = argv[1] if len(argv) > 1 else ""
    if command == "toc":
        print(json.dumps(heading_pages(pymupdf.open(argv[2])), ensure_ascii=False, indent=1))
        return 0
    if command == "check":
        commit = argv[argv.index("--commit") + 1] if "--commit" in argv else REPORT_COMMIT
        return 1 if check(argv[2], commit) else 0
    if command == "sheets":
        sheets(argv[2], argv[3], int(argv[4]) if len(argv) > 4 else 40)
        return 0
    if command == "page":
        pymupdf.open(argv[2])[int(argv[4]) - 1].get_pixmap(dpi=110).save(argv[3])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
