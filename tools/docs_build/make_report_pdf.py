"""Build docs/Castle_Siege_Final_Report.pdf from docs/M5_final_report.md, then check it.

    python tools/docs_build/make_report_pdf.py [--commit 4200534] [--out docs/Castle_Siege_Final_Report.pdf]

Prints the report with headless Chrome (build_report_pdf.js) until the page numbers in the contents
stop changing (normally two passes: the first finds where each section starts, the second prints the
contents with those numbers), then runs check_report_pdf.check on the result: every heading found,
Appendices B and C complete and identical to `git show <commit>:<file>`, no missing characters and no
private paths. The PDF is written to --out only if every check passes. Exit code 1 otherwise.

Needs Node.js with `npm ci` done in tools/docs_build, Google Chrome (or CHROME_PATH) and PyMuPDF.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

import check_report_pdf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def print_pass(out, toc_file, commit):
    command = ["node", str(HERE / "build_report_pdf.js"), str(out), "--commit", commit]
    if toc_file:
        command += ["--toc", str(toc_file)]
    summary = json.loads(subprocess.run(command, check=True, capture_output=True, text=True,
                                        encoding="utf-8").stdout.strip().splitlines()[-1])
    return summary


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--commit", default=check_report_pdf.REPORT_COMMIT)
    parser.add_argument("--out", default=str(ROOT / "docs" / "Castle_Siege_Final_Report.pdf"))
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="castle-report-") as work:
        work = Path(work)
        toc, toc_file = None, None
        for number in range(1, 5):
            pdf = work / f"pass{number}.pdf"
            summary = print_pass(pdf, toc_file, options.commit)
            found = check_report_pdf.heading_pages(pymupdf.open(pdf))
            print(f"pass {number}: {pymupdf.open(pdf).page_count} pages, images {summary['imagesLoaded']}/"
                  f"{summary['images']}, captions {summary['captions']}, code lines {summary['codeLines']}")
            if found == toc:
                break
            toc = found
            toc_file = work / f"toc{number}.json"
            toc_file.write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
        else:
            print("NOT BUILT: the page numbers in the contents did not settle")
            return 1
        print("contents:", json.dumps(toc, ensure_ascii=False))
        if summary["imagesLoaded"] != summary["images"]:
            print("NOT BUILT: an image did not load")
            return 1
        if check_report_pdf.check(pdf, options.commit):
            print("NOT BUILT: the checks above failed; nothing was written")
            return 1
        Path(options.out).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pdf, options.out)
    print("written:", Path(options.out).resolve().relative_to(ROOT) if Path(options.out).resolve().is_relative_to(ROOT)
          else options.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
