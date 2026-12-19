#!/usr/bin/env python3
# scripts/clear-checkboxes-as-well.py
#
# Checklist Review: "Clear All Filters" now also resets the 11 view checkboxes (count charts, weight distribution,
# distance/odds/venue heatmaps, prize over time, both condition timelines, both matrices, filtered results table)
# and their sub-options (second-filter choices, minimums, color mode) back to their defaults.
#
# Stop Streamlit before running: python scripts/clear-checkboxes-as-well.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
CV_FN = r'''# CLEAR_REVIEW_VIEW_V1
def _cv_reset_review_view(owner_id):
    prefixes = (
        "review_stacked_count_charts_", "review_weight_standard_distribution_", "review_heatmap_",
        "review_prize_over_time_", "review_condition_timeline_", "review_matrix_",
        "review_jockey_venue_", "review_results_table_",
    )
    suffix = f"_{owner_id}"
    for key in list(st.session_state.keys()):
        if isinstance(key, str) and key.startswith(prefixes) and key.endswith(suffix):
            st.session_state.pop(key, None)
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def insert_after(self, statement, text):
        eol = self.eol(statement.end_lineno)
        prefix = "" if self.lines[statement.end_lineno - 1].endswith(("\n", "\r")) else eol
        position = self.starts[statement.end_lineno - 1] + len(self.lines[statement.end_lineno - 1])
        return (position, position, prefix + self.indent(statement.lineno) + text + eol)

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "render_checklist_review_page" not in functions or "main" not in functions:
        raise ValueError("The Checklist Review page was not found.")
    if "_cv_reset_review_view" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    branches = [n for n in ast.walk(review) if isinstance(n, ast.If)
                and any(isinstance(c, ast.Constant) and c.value == "Clear All Filters" for c in ast.walk(n.test))]
    if len(branches) != 1:
        raise ValueError("The Clear All Filters button was not recognized.")
    body = branches[0].body
    anchors = [n for n in body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
               and isinstance(n.value.func, ast.Name) and n.value.func.id == "reset_second_filter_values"]
    if len(anchors) != 1:
        raise ValueError("The Clear All Filters handler was not recognized.")
    anchor = anchors[0]
    text = "_cv_reset_review_view(owner_id)"
    body.insert(body.index(anchor) + 1, ast.parse(text).body[0])
    main = functions["main"]
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(CV_FN).body
    edits = [source.insert_after(anchor, text), (source.starts[main.lineno - 1], source.starts[main.lineno - 1], source.block(CV_FN))]
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<clear-checkboxes-as-well>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the Clear All Filters update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Make Clear All Filters also reset the Checklist Review view checkboxes.")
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
        print("The checkbox reset is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-clear-checkboxes-{stamp}.bak")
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
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
