#!/usr/bin/env python3
# scripts/change-horse-birthday-filter-location.py
#
# Requires scripts/fix-inputs20261212.py.
# Moves "Days Since Horse Birthday (on race day)" from the right to the left column of
# Search and Filter Checklists in Checklist Review, because the right column has many more inputs.
#
# Stop Streamlit before running: python scripts/change-horse-birthday-filter-location.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

TARGET = "_bd_review_filter_controls"


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def line_start(self, node):
        return self.starts[node.lineno - 1]

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    reviews = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "render_checklist_review_page"]
    if len(reviews) != 1:
        raise ValueError("Cannot find render_checklist_review_page.")
    review = reviews[0]
    controls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                and isinstance(n.value.func, ast.Name) and n.value.func.id == TARGET]
    if len(controls) != 1:
        raise ValueError("The Days Since Horse Birthday filter is not inside Search and Filter Checklists. Run scripts/fix-inputs20261212.py first.")
    statement = controls[0]
    withs = {w.items[0].context_expr.id: w for w in ast.walk(review)
             if isinstance(w, ast.With) and len(w.items) == 1 and isinstance(w.items[0].context_expr, ast.Name)}
    pairs = []
    for node in ast.walk(review):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "st.columns"
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple) and len(node.targets[0].elts) == 2
                and all(isinstance(e, ast.Name) for e in node.targets[0].elts)):
            left_name, right_name = (e.id for e in node.targets[0].elts)
            if left_name in withs and right_name in withs:
                pairs.append((withs[left_name], withs[right_name]))
    owners = [(left, right) for left, right in pairs if any(n is statement for n in ast.walk(left)) or any(n is statement for n in ast.walk(right))]
    if len(owners) != 1:
        raise ValueError("Cannot find the left and right filter columns around the birthday filter.")
    left, right = owners[0]
    if any(n is statement for n in ast.walk(left)):
        return source_text, False
    if statement not in right.body or len(right.body) < 2:
        raise ValueError("The birthday filter is not directly inside the right filter column.")
    last = left.body[-1]
    text = ast.unparse(statement)
    eol = source.eol(last.end_lineno)
    prefix = "" if source.lines[last.end_lineno - 1].endswith(("\n", "\r")) else eol
    insert_at = source.line_end(last)
    insertion = (insert_at, insert_at, prefix + source.indent(last.lineno) + text + eol)
    deletion = (source.line_start(statement), source.line_end(statement), "")
    right.body.remove(statement)
    left.body.append(statement)
    updated = source_text
    for start, end, new in sorted([insertion, deletion], reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<change-horse-birthday-filter-location>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the filter move.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Move the Days Since Horse Birthday filter to the left filter column.")
    parser.add_argument("app_file", nargs="?", default="app.py")
    app = Path(parser.parse_args().app_file).resolve()
    if not app.is_file():
        raise SystemExit(f"Application file not found: {app}")
    original = app.read_bytes()
    try:
        updated, changed = patch_source(original.decode("utf-8-sig"))
    except Exception as error:
        raise SystemExit(f"Validation failed. Application was not changed.\n{error}") from error
    if not changed:
        print("The Days Since Horse Birthday filter is already in the left column.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-birthday-filter-location-{stamp}.bak")
    temporary = None
    try:
        if app.read_bytes() != original:
            raise RuntimeError("Application changed during validation. Retry.")
        shutil.copy2(app, backup)
        if backup.read_bytes() != original:
            raise RuntimeError("Source backup verification failed.")
        encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        with tempfile.NamedTemporaryFile(mode="w", encoding=encoding, newline="", dir=app.parent,
                                         prefix=f".{app.name}.", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(updated)
        shutil.copymode(app, temporary)
        if app.read_bytes() != original:
            raise RuntimeError("Application changed before replacement. Retry.")
        temporary.replace(app)
        temporary = None
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    print(f"Updated application: {app}")
    print(f"Source backup: {backup}")
    print("Days Since Horse Birthday (on race day) now appears at the end of the left filter column.")
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
