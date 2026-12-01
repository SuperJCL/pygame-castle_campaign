"""Check that the game modules changed only in comments, docstrings and blank lines.

Each file is compared with its version on a git ref (default: main):
1. AST: the docstrings (the first string of the module and of each class and function) are removed
   from both versions, then ast.dump() must be equal, so everything that runs is unchanged.
2. Code text: every line without its comment, skipping blank, comment-only and docstring lines.
   The two lists must be identical, so no code was rewrapped or re-indented either.

usage: python tools/verify_doc_only.py [--base REF] [file.py ...]
With no files, every .py file in the project folder is checked. Exit status 1 if a check fails.

A change that moves line breaks in the code fails check 2 here; tools/verify_format.py checks such a
layout-only change instead (the whole AST, docstrings included, and every comment stay the same).
"""
import argparse
import ast
import io
import pathlib
import subprocess
import sys
import tokenize

ROOT = pathlib.Path(__file__).resolve().parent.parent


def docstring_nodes(tree):
    """(node, docstring expression) for the module and every class and function that has one."""
    for node in [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef,
                                                                       ast.AsyncFunctionDef))]:
        body = getattr(node, "body", [])
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                and isinstance(body[0].value.value, str):
            yield node, body[0]


def without_docstrings(tree):
    """Remove every docstring from `tree` (in place). Returns how many there were."""
    count = 0
    for node, _ in list(docstring_nodes(tree)):
        node.body = node.body[1:] or [ast.Pass()]
        count += 1
    return count


def code_lines(text):
    """The code of each line, comments cut off; blank, comment-only and docstring lines skipped."""
    doc_lines = set()
    for _, expr in docstring_nodes(ast.parse(text)):
        doc_lines.update(range(expr.lineno, expr.end_lineno + 1))
    comment_at = {tok.start[0]: tok.start[1]
                  for tok in tokenize.generate_tokens(io.StringIO(text).readline) if tok.type == tokenize.COMMENT}
    lines = []
    for number, line in enumerate(text.split("\n"), start=1):
        if number in doc_lines:
            continue
        line = line[:comment_at.get(number, len(line))].rstrip()
        if line:
            lines.append(line)
    return lines


def check(name, base):
    """Compare ROOT/name with its version on `base`. Returns True if only documentation changed."""
    shown = subprocess.run(["git", "-C", str(ROOT), "show", f"{base}:{name}"],
                           capture_output=True, text=True, encoding="utf-8")
    if shown.returncode != 0:
        print(f"{name:20} SKIP  not on {base}")
        return True
    old, new = shown.stdout, (ROOT / name).read_text(encoding="utf-8")
    try:
        old_tree, new_tree = ast.parse(old), ast.parse(new)
    except SyntaxError as error:
        print(f"{name:20} FAIL  syntax error: {error}")
        return False
    old_docs, new_docs = without_docstrings(old_tree), without_docstrings(new_tree)
    same_ast = ast.dump(old_tree, include_attributes=False) == ast.dump(new_tree, include_attributes=False)
    old_code, new_code = code_lines(old), code_lines(new)
    same_code = old_code == new_code
    print(f"{name:20} {'OK  ' if same_ast and same_code else 'FAIL'}  ast={'same' if same_ast else 'DIFFERENT'}"
          f"  code={'same' if same_code else 'DIFFERENT'}  docstrings {old_docs} -> {new_docs}")
    if not same_code:
        for number, (a, b) in enumerate(zip(old_code, new_code), start=1):
            if a != b:
                print(f"    first difference, code line {number}:\n      - {a}\n      + {b}")
                break
        else:
            print(f"    code lines: {len(old_code)} -> {len(new_code)}")
    return same_ast and same_code


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="main", help="the git ref to compare with (default: main)")
    parser.add_argument("files", nargs="*", help="files relative to the project folder (default: all *.py there)")
    args = parser.parse_args()
    files = args.files or sorted(path.name for path in ROOT.glob("*.py"))
    results = [check(name, args.base) for name in files]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
