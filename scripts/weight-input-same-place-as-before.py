#!/usr/bin/env python3
# scripts/weight-input-same-place-as-before.py
# Checklist Review > Edit Checklist: puts Horse Weight, Previous Weight and Weight Change back inside the edit form,
# in their original places (Horse Weight and Previous Weight in the right column, Weight Change above Memo).
# Pressing Enter in any of these fields submits the form, so the update is saved and shown. The automatic Previous
# Weight (unchanged weight) and the Race Checklist page behavior from the previous patch are kept.
# Run with Streamlit stopped: python scripts/weight-input-same-place-as-before.py app.py   (a verified backup is made)

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

CALL = "edit_horse_weight, edit_previous_weight, edit_weight_change = _uw_live_weights(owner_id, entry)"
HORSE_WEIGHT = ("edit_horse_weight = st.number_input('Horse Weight (kg)', min_value=0.0, max_value=999.9, "
                "value=float(entry.get('horse_weight') or 0.0), step=0.1, key=_pw_editor_keys(owner_id, entry['id'])['weight'])")
PREVIOUS_WEIGHT = "edit_previous_weight = _pw_editor_previous_input(owner_id, entry)"
WEIGHT_CHANGE = ("edit_weight_change = st.number_input('Weight Change (kg) (optional)', min_value=-999.9, max_value=999.9, "
                 "value=float(entry.get('weight_change') or 0.0), step=0.1, "
                 "help='Enter a negative value for weight loss. For weight gain, enter the number without a + sign.', "
                 "key=_pw_editor_keys(owner_id, entry['id'])['change'])")


class Text:
    def __init__(self, source):
        self.source = source
        self.newline = "\r\n" if "\r\n" in source else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", source)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def span(self, node):
        return self.starts[node.lineno - 1], self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def segment(self, node):
        start, end = self.span(node)
        return self.source[start:end].replace("\r\n", "\n")


def only_line(lines, needle, label):
    hits = [i for i, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        raise ValueError(f"{label}: the expected line was not found exactly once. The app may differ from the expected version.")
    return hits[0]


def before_line(lines, needle, statement, label):
    index = only_line(lines, needle, label)
    line = lines[index]
    lines.insert(index, line[:len(line) - len(line.lstrip(" "))] + statement)


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    editor = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "render_checklist_editor"), None)
    if editor is None:
        raise ValueError("render_checklist_editor was not found.")
    body = text.segment(editor)
    if CALL not in body:
        return source_text, False
    lines = body.split("\n")
    del lines[only_line(lines, CALL, "live weight call")]
    before_line(lines, "clear_stored_horse_weight = st.checkbox(", HORSE_WEIGHT, "clear weight checkbox")
    before_line(lines, "clear_stored_horse_weight = st.checkbox(", PREVIOUS_WEIGHT, "clear weight checkbox")
    before_line(lines, "edit_memo = st.text_area('Memo'", WEIGHT_CHANGE, "memo")
    new_body = "\n".join(lines)
    if text.newline != "\n":
        new_body = new_body.replace("\n", text.newline)
    start, end = text.span(editor)
    updated = source_text[:start] + new_body + source_text[end:]
    expected = ast.parse(source_text)
    parsed = ast.parse("\n".join(lines)).body[0]
    parsed.decorator_list = editor.decorator_list
    expected.body[expected.body.index(next(n for n in expected.body if isinstance(n, ast.FunctionDef) and n.name == "render_checklist_editor"))] = parsed
    compile(updated, "<weight-input-same-place-as-before>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(expected, include_attributes=False):
        raise ValueError("Unexpected changes outside the editor weight fields.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Put the Checklist Review weight inputs back inside the edit form.")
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
        print("The weight inputs are already inside the edit form.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-weight-same-place-{stamp}.bak")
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
