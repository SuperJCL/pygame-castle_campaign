"""Check that the game modules changed only in their layout: line breaks, spaces and brackets.

Each file is compared with its version on a git ref (--base, default: main):
  ast       the whole AST, docstrings included, must be equal (ast.dump() without positions), so every
            statement, name, value and docstring is the same, and so is the order of the imports;
            nothing is normalised before the comparison
  comments  the same comments, with the same text, in the same order
  docs      the same docstrings (the module, every class and every function)
  blank     the same number of blank lines
  stmts     no two statements share a line unless they already did (nothing was put on one line)
  width     no line is wider than --width characters (default 110)

--executable checks only what runs: the AST with every docstring removed must be equal. Use it with
an older --base when comments and docstrings were also edited since then (comments are not in the AST).

verify_doc_only.py asks a different question. It passes when only comments, docstrings and blank
lines changed: the AST without docstrings is equal, and every line of code has the same text, so not
even a line break in the code moved. This tool passes when only the layout of the code changed: lines
may be joined or split, but the whole AST, every comment and every docstring stay as they were.

usage: python tools/verify_format.py [--base REF] [--new REF] [--executable] [--width N] [file.py ...]
The files in the project folder are checked, or those of commit --new. With no files, every .py file
at the top of the project folder (or of --new) is checked. Exit status 1 if a check fails.
"""
import argparse
import ast
import io
import pathlib
import subprocess
import sys
import tokenize

ROOT = pathlib.Path(__file__).resolve().parent.parent


def git(*args):
    """Run git in the project folder; None if it fails (for example, a file not in that commit)."""
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)
    return done.stdout.decode("utf-8") if done.returncode == 0 else None


def read(name, ref):
    """The text of `name` on `ref`, or in the project folder if ref is None; line endings as \\n."""
    if ref is None:
        path = ROOT / name
        text = path.read_bytes().decode("utf-8") if path.is_file() else None
    else:
        text = git("show", f"{ref}:{name}")
    return None if text is None else text.replace("\r\n", "\n")


def dump(tree):
    return ast.dump(tree, include_attributes=False)


def scopes(tree):
    """The module and every class and function, in a fixed order."""
    return [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef,
                                                                  ast.AsyncFunctionDef))]


def without_docstrings(tree):
    """Remove every docstring from `tree` (in place) and return it."""
    for node in scopes(tree):
        if ast.get_docstring(node, clean=False) is not None:
            node.body = node.body[1:] or [ast.Pass()]
    return tree


def comments(text):
    tokens = tokenize.generate_tokens(io.StringIO(text).readline)
    return [t.string for t in tokens if t.type == tokenize.COMMENT]


def first_difference(old_items, new_items):
    """(number, old item, new item) where the two lists first differ, counting from 1; None if equal."""
    for number in range(1, max(len(old_items), len(new_items)) + 1):
        a = old_items[number - 1] if number <= len(old_items) else None
        b = new_items[number - 1] if number <= len(new_items) else None
        if a != b:
            return number, a, b
    return None


def ast_difference(old_tree, new_tree):
    """Where the first top-level statement that differs starts, in the old and the new file."""
    number, a, b = first_difference([dump(n) for n in old_tree.body], [dump(n) for n in new_tree.body])
    where = [f"{label} line {tree.body[number - 1].lineno}" for label, tree, item in
             (("old", old_tree, a), ("new", new_tree, b)) if item is not None]
    return f"first differing top-level statement: number {number} ({', '.join(where)})"


def joined_statements(old_tree, new_tree):
    """Lines of the new file holding statements that were on different lines before (equal ASTs)."""
    old_lines = [n.lineno for n in ast.walk(old_tree) if isinstance(n, ast.stmt)]
    new_lines = [n.lineno for n in ast.walk(new_tree) if isinstance(n, ast.stmt)]
    old_line_of = {}
    return sorted({new for old, new in zip(old_lines, new_lines) if old_line_of.setdefault(new, old) != old})


def line_count(text):
    return len(text.rstrip("\n").split("\n"))


def check(name, base, new_ref, executable, width_limit):
    """Compare `name` with its version on `base`. Returns True if every check passes."""
    old, new = read(name, base), read(name, new_ref)
    if old is None or new is None:
        print(f"FAIL {name:20} not in {base if old is None else new_ref or 'the project folder'}")
        return False
    try:
        old_tree, new_tree = ast.parse(old), ast.parse(new)
    except SyntaxError as error:
        print(f"FAIL {name:20} syntax error: {error}")
        return False
    results, notes = {}, []
    if executable:
        old_tree, new_tree = without_docstrings(old_tree), without_docstrings(new_tree)
        results["executable ast"] = dump(old_tree) == dump(new_tree)
        if not results["executable ast"]:
            notes.append(ast_difference(old_tree, new_tree))
    else:
        results["ast"] = dump(old_tree) == dump(new_tree)
        if not results["ast"]:
            notes.append(ast_difference(old_tree, new_tree))
        old_comments, new_comments = comments(old), comments(new)
        results["comments"] = old_comments == new_comments
        if not results["comments"]:
            number, a, b = first_difference(old_comments, new_comments)
            notes.append(f"comment {number} differs:\n      - {a}\n      + {b}")
        results["docs"] = ([ast.get_docstring(n, clean=False) for n in scopes(old_tree)]
                           == [ast.get_docstring(n, clean=False) for n in scopes(new_tree)])
        blank_old = sum(1 for line in old.split("\n") if not line.strip())
        blank_new = sum(1 for line in new.split("\n") if not line.strip())
        results["blank"] = blank_old == blank_new
        if not results["blank"]:
            notes.append(f"blank lines {blank_old} -> {blank_new}")
        if results["ast"]:  # statements can only be matched one to one when the ASTs are equal
            joined = joined_statements(old_tree, new_tree)
            results["stmts"] = not joined
            if joined:
                notes.append(f"statements put on one line at new line(s) {joined[:10]}")
        wide = [number for number, line in enumerate(new.split("\n"), start=1) if len(line) > width_limit]
        results["width"] = not wide
        if wide:
            notes.append(f"{len(wide)} line(s) wider than {width_limit}: {wide[:10]}")
    ok = all(results.values())
    widest = max(len(line) for line in new.split("\n"))
    checks = " ".join(f"{k}={'ok' if v else 'NO'}" for k, v in results.items())
    print(f"{'OK  ' if ok else 'FAIL'} {name:20} {checks}  "
          f"lines {line_count(old)} -> {line_count(new)}, widest {widest}")
    for note in notes:
        print("    " + note)
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="main", help="the git ref to compare with (default: main)")
    parser.add_argument("--new", help="a git ref to check instead of the files in the project folder")
    parser.add_argument("--executable", action="store_true", help="compare only the AST without docstrings")
    parser.add_argument("--width", type=int, default=110, help="the widest line allowed (default: 110)")
    parser.add_argument("files", nargs="*",
                        help="files relative to the project folder (default: all *.py there)")
    args = parser.parse_args()
    if args.files:
        files = args.files
    elif args.new:
        listed = git("ls-tree", "--name-only", args.new) or ""
        files = sorted(n for n in listed.split() if n.endswith(".py"))
    else:
        files = sorted(path.name for path in ROOT.glob("*.py"))
    print(f"base {args.base}, new {args.new or 'the project folder'}, "
          f"{'executable code only' if args.executable else 'formatting only'}, {len(files)} file(s)")
    results = [check(name, args.base, args.new, args.executable, args.width) for name in files]
    passed = bool(results) and all(results)
    print("PASSED" if passed else "FAILED")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
