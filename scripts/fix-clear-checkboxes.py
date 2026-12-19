#!/usr/bin/env python3
# scripts/fix-clear-checkboxes.py
#
# Requires scripts/clear-checkboxes-as-well.py.
# Fix: Clear All Filters removed the saved checkbox values, but the browser kept showing them as checked.
# The reset now assigns explicit defaults instead (checkboxes -> unchecked, color mode -> Top-3 rate, minimums and
# jockey limit -> their default numbers), which Streamlit pushes to the browser.
#
# Stop Streamlit before running: python scripts/fix-clear-checkboxes.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
CV_NEW = r'''def _cv_reset_review_view(owner_id):
    prefixes = (
        "review_stacked_count_charts_", "review_weight_standard_distribution_", "review_heatmap_",
        "review_prize_over_time_", "review_condition_timeline_", "review_matrix_",
        "review_jockey_venue_", "review_results_table_",
    )
    defaults = {
        "review_matrix_mode_": "Top-3 rate", "review_jockey_venue_mode_": "Top-3 rate",
        "review_heatmap_venue_minimum_": 3, "review_matrix_minimum_": 1,
        "review_jockey_venue_cell_minimum_": 1, "review_jockey_venue_jockey_minimum_": 3,
        "review_jockey_venue_jockey_limit_": 20,
    }
    suffix = f"_{owner_id}"
    for key in list(st.session_state.keys()):
        if not (isinstance(key, str) and key.startswith(prefixes) and key.endswith(suffix)):
            continue
        stem = key[:len(key) - len(str(owner_id))]
        current = st.session_state.get(key)
        if stem in defaults:
            st.session_state[key] = defaults[stem]
        elif isinstance(current, bool):
            st.session_state[key] = False
        else:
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

    def line_start(self, node):
        return self.starts[node.lineno - 1]

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def text_of(self, text, gap):
        return text.strip().replace("\n", self.newline) + self.newline * gap


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "_cv_reset_review_view" not in functions:
        raise ValueError("Run scripts/clear-checkboxes-as-well.py first.")
    old = functions["_cv_reset_review_view"]
    if "review_matrix_mode_" in ast.get_source_segment(source_text, old):
        return source_text, False
    start, end = source.line_start(old), source.line_end(old)
    updated = source_text[:start] + source.text_of(CV_NEW, 0) + source_text[end:]
    tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(CV_NEW).body
    compile(updated, "<fix-clear-checkboxes>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the reset function.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Make Clear All Filters really uncheck the Checklist Review view checkboxes.")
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
        print("The checkbox reset fix is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-fix-clear-checkboxes-{stamp}.bak")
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
