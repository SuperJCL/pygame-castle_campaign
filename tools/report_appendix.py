"""Documentation tooling (M5.5): copy the submitted source code into the final report, then check it.

    python tools/report_appendix.py generate --commit 4200534
    python tools/report_appendix.py verify --commit 4200534

4200534 is the submitted source (v1.0.1): the gameplay code frozen at bc75e51 with shorter comments and
docstrings and a 110-column layout; the code that runs is the same (tools/verify_format.py --executable).

generate  Replaces everything between the markers <!-- source-appendix:start --> and
          <!-- source-appendix:end --> in docs/M5_final_report.md with Appendix B (the 12
          runtime modules) and Appendix C (tools/exp_balance.py, the balance experiment). Each
          file is read with `git show <commit>:<file>` and printed whole in a fenced Python block,
          after a table of its line count and SHA-256.
verify    Reads every block back out of the report and checks, file by file: the same files in
          the same order; the same bytes as `git show <commit>:<file>`; the line count and the
          SHA-256 in the table; the same text as the file in the working folder (only the line
          endings may differ there: Git may check files out with CRLF); and that the commit has no
          other runtime module at the top level. Exits with 1 if anything differs.

Not part of the game: nothing here is imported by the game or the tests.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "M5_final_report.md"
START, END = "<!-- source-appendix:start -->", "<!-- source-appendix:end -->"
RUNTIME = [  # (file, what it holds), in the order the report prints them
    ("main.py", "Game: the window, screens, input, drawing, the computer's turn, the match log and the main loop"),
    ("battle.py", "Battle, Team, Cannon, Projectile: physics, collision, explosions, EXP, turns, victory"),
    ("characters.py", "Character and its six roles; the damage formula; the two EXP progressions"),
    ("castle.py", "Block, Castle and the cover-layout rules"),
    ("ai.py", "AIController and Plan: the computer opponent"),
    ("animation.py", "CannonRun and PendingShot: the run to the cannon"),
    ("battle_feedback.py", "Combat-log and match-log text, attack summaries, ShotRecord"),
    ("setup_choices.py", "TeamSelection (roles, names) and CoverSetup"),
    ("match_log.py", "MatchLog: one log file per match"),
    ("reflex_aim.py", "AimSwing: the swinging barrel of Reflex Aim"),
    ("drawing.py", "Colours, figures, cover blocks, the background, plates, Button"),
    ("sound.py", "Sound effects made in code and SoundBoard"),
]
SUPPORT = [("tools/exp_balance.py", "The seeded EXP balance experiment (not part of the game)")]


def git_show(commit, path):
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, check=True,
                          capture_output=True).stdout


def full_commit(commit):
    return subprocess.run(["git", "rev-parse", commit], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def lines_of(data):
    return len(data.decode("utf-8").splitlines())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def section(letter, files, commit, intro):
    blobs = [git_show(commit, path) for path, _ in files]
    parts = [intro, "", "| | File | Lines | SHA-256 of the file | Contents |", "|---|---|---|---|---|"]
    for number, ((path, what), blob) in enumerate(zip(files, blobs), start=1):
        parts.append(f"| {letter}.{number} | `{path}` | {lines_of(blob)} | `{sha(blob)}` | {what} |")
    for number, ((path, _), blob) in enumerate(zip(files, blobs), start=1):
        text = blob.decode("utf-8")
        parts += ["", f"### {letter}.{number} `{path}` ({lines_of(blob)} lines)", "", "```python",
                  text.rstrip("\n"), "```"]
    return parts, blobs


def generate(commit):
    long = full_commit(commit)
    short = long[:7]
    runtime_total = sum(lines_of(git_show(commit, path)) for path, _ in RUNTIME)
    intro_b = (f"The {len(RUNTIME)} runtime modules of the game, {runtime_total} lines in total, copied by "
               f"`tools/report_appendix.py` from commit `{short}` (`{long}`), not by hand. "
               "Every comment and every space of indentation is kept. The same tool checked each "
               "block below against the commit: same bytes, same line count, same SHA-256. The tests "
               "(`tests/`, 14 files) and the tools are submitted with the code; the balance experiment "
               "is printed in Appendix C. In the PDF, line numbers are printed beside the code, and a "
               "line too long for the page continues on the next printed row, indented.")
    part_b, _ = section("B", RUNTIME, commit, intro_b)
    support_total = sum(lines_of(git_show(commit, path)) for path, _ in SUPPORT)
    intro_c = (f"Supporting experiment code, {support_total} lines, copied and checked the same way from "
               f"commit `{short}`. It is not part of the game: it plays seeded computer-versus-computer "
               "matches with the real rules to compare the two EXP progressions (section 6.4).")
    part_c, _ = section("C", SUPPORT, commit, intro_c)
    block = [START, "## Appendix B — Complete Python source code", ""] + part_b
    block += ["", "## Appendix C — Supporting experiment code", ""] + part_c + [END]
    report = REPORT.read_text(encoding="utf-8")
    head, rest = report.split(START, 1)
    _, tail = rest.split(END, 1)
    REPORT.write_text(head + "\n".join(block) + tail, encoding="utf-8", newline="\n")
    print(f"Appendix B: {len(RUNTIME)} files, {runtime_total} lines; Appendix C: {len(SUPPORT)} file, "
          f"{support_total} lines; from {short}.")


def verify(commit):
    report = REPORT.read_text(encoding="utf-8")
    appendix = report.split(START, 1)[1].split(END, 1)[0]
    found = re.findall(r"^### ([BC])\.(\d+) `([^`]+)` \((\d+) lines\)\n\n```python\n(.*?)\n```$",
                       appendix, flags=re.S | re.M)
    table = {path: (int(count), digest) for path, count, digest in
             re.findall(r"^\| [BC]\.\d+ \| `([^`]+)` \| (\d+) \| `([0-9a-f]{64})` \|", appendix, flags=re.M)}
    expected = [path for path, _ in RUNTIME + SUPPORT]
    problems = []
    if [path for _, _, path, _, _ in found] != expected:
        problems.append(f"files or order differ: {[path for _, _, path, _, _ in found]}")
    print(f"{'file':24} {'lines':>6}  {'commit bytes':12} {'table':6} {'working file':12}")
    for _, _, path, heading_lines, text in found:
        try:
            blob = git_show(commit, path)
        except subprocess.CalledProcessError:              # the file is not in that commit
            print(f"{path:24} {'-':>6}  {'MISSING':12}")
            problems.append(f"{path} is not in commit {commit}")
            continue
        printed = (text + "\n").encode("utf-8")
        same_commit = printed == blob
        count, digest = table.get(path, (None, None))
        same_table = count == lines_of(blob) == int(heading_lines) and digest == sha(blob) == sha(printed)
        working = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        same_working = working == blob
        print(f"{path:24} {lines_of(blob):>6}  {'same' if same_commit else 'DIFFERENT':12} "
              f"{'ok' if same_table else 'WRONG':6} {'same' if same_working else 'DIFFERENT':12}")
        if not (same_commit and same_table and same_working):
            problems.append(path)
    top = subprocess.run(["git", "ls-tree", "--name-only", commit], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout.split()
    extra = sorted(set(name for name in top if name.endswith(".py")) - {path for path, _ in RUNTIME})
    if extra:
        problems.append(f"runtime modules missing from Appendix B: {extra}")
    total = sum(lines_of(git_show(commit, path)) for path, _ in RUNTIME if path in top)
    print(f"Appendix B: {len(RUNTIME)} runtime modules, {total} lines in the commit; Appendix C: "
          f"{', '.join(path for path, _ in SUPPORT)}; commit {full_commit(commit)}")
    if problems:
        print("NOT VERIFIED:", "; ".join(problems))
        return 1
    print("VERIFIED: every block is byte-for-byte the commit's file, with the right line count and SHA-256.")
    return 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("generate", "verify"))
    parser.add_argument("--commit", required=True)
    options = parser.parse_args()
    if options.command == "generate":
        generate(options.commit)
        return 0
    return verify(options.commit)


if __name__ == "__main__":
    sys.exit(main())
