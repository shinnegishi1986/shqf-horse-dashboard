#!/usr/bin/env python3
# scripts/update-weight-and-update-behavior.py
# 1. Checklist Review > Edit Checklist: Horse Weight, Previous Weight and Weight Change are now live fields above the
#    form. Type a value and press Enter: the missing one is calculated immediately (like the Race Checklist page).
# 2. If you type a Horse Weight and no Weight Change, the weight is treated as unchanged: Previous Weight is filled
#    with the same value (Race Checklist and Edit Checklist). Typing a Previous Weight or Weight Change afterwards
#    recalculates normally; retyping the Horse Weight keeps the auto-filled Previous Weight in step.
# Run with Streamlit stopped: python scripts/update-weight-and-update-behavior.py app.py   (a verified backup is made)
NEW_LINK = r'''def _pw_link(weight_key, previous_key, change_key, source):
    weight = _pw_number(st.session_state.get(weight_key))
    previous = _pw_number(st.session_state.get(previous_key))
    change = _pw_number(st.session_state.get(change_key))
    auto_key = previous_key + "_auto"
    auto = st.session_state.get(auto_key)
    if source == "weight":
        if weight > 0 and previous > 0 and change == 0 and auto is not None and abs(previous - auto) < 1e-9:
            previous = weight
            st.session_state[auto_key] = weight
        elif weight > 0 and previous > 0:
            change = weight - previous
        elif weight > 0 and change != 0 and weight - change > 0:
            previous = weight - change
        elif weight > 0 and change == 0:
            previous = weight
            st.session_state[auto_key] = weight
    elif source == "previous":
        st.session_state.pop(auto_key, None)
        if previous > 0 and weight > 0:
            change = weight - previous
        elif previous > 0 and change != 0 and previous + change > 0:
            weight = previous + change
    else:
        st.session_state.pop(auto_key, None)
        if weight > 0 and weight - change > 0:
            previous = weight - change
        elif previous > 0 and previous + change > 0:
            weight = previous + change
    limit = lambda value, low, high: min(high, max(low, round(value, 1)))
    st.session_state[weight_key] = limit(weight, 0.0, 999.9)
    st.session_state[previous_key] = limit(previous, 0.0, 999.9)
    st.session_state[change_key] = limit(change, -999.9, 999.9)'''
NEW_RESOLVE = r'''def _pw_resolve(weight, previous, change):
    weight, previous, change = _pw_number(weight), _pw_number(previous), _pw_number(change)
    if weight > 0 and previous > 0:
        change = round(weight - previous, 1)
    elif weight > 0 and change != 0 and weight - change > 0:
        previous = round(weight - change, 1)
    elif weight > 0 and change == 0:
        previous = round(weight, 1)
    return previous, change'''
UW_BLOCK = r'''# WEIGHT_LIVE_V1
def _uw_live_weights(owner_id, entry):
    from contextlib import closing
    keys = _pw_editor_keys(owner_id, entry["id"])
    if keys["weight"] not in st.session_state:
        st.session_state[keys["weight"]] = float(entry.get("horse_weight") or 0.0)
    if keys["change"] not in st.session_state:
        st.session_state[keys["change"]] = float(entry.get("weight_change") or 0.0)
    if keys["previous"] not in st.session_state:
        _pw_ensure_column()
        with closing(get_db_connection()) as conn:
            row = conn.execute("SELECT previous_horse_weight FROM checklists WHERE id = ? AND owner_id = ?",
                               (entry["id"], owner_id)).fetchone()
        st.session_state[keys["previous"]] = float(row[0]) if row and row[0] else None
    args = (keys["weight"], keys["previous"], keys["change"])
    first, second, third = st.columns(3)
    with first:
        weight = st.number_input("Horse Weight (kg)", min_value=0.0, max_value=999.9, step=0.1, key=keys["weight"],
                                 on_change=_pw_link, args=args + ("weight",))
    with second:
        previous = st.number_input("Previous Weight (kg) (optional)", min_value=0.0, max_value=999.9, value=None, step=0.1,
                                   key=keys["previous"], on_change=_pw_link, args=args + ("previous",))
    with third:
        change = st.number_input("Weight Change (kg) (optional)", min_value=-999.9, max_value=999.9, step=0.1, key=keys["change"],
                                 on_change=_pw_link, args=args + ("change",),
                                 help="Negative for weight loss. Type a value and press Enter to recalculate the others.")
    st.caption("Press Enter after typing a weight: the missing one of Horse Weight, Previous Weight and Weight Change is "
               "calculated. If you type only Horse Weight, Previous Weight is set to the same value (unchanged).")
    return weight, previous, change
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("_pw_link", "_pw_resolve", "_pw_editor_keys", "_pw_ensure_column", "render_checklist_editor", "main")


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
        last = node.end_lineno
        return self.starts[node.lineno - 1], self.starts[last - 1] + len(self.lines[last - 1])

    def segment(self, node):
        start, end = self.span(node)
        return self.source[start:end].replace("\r\n", "\n")

    def out(self, text):
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def only_line(lines, needle, label):
    hits = [i for i, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        raise ValueError(f"{label}: the expected line was not found exactly once. The app may differ from the expected version.")
    return hits[0]


def remove_line(text, needle, label):
    lines = text.split("\n")
    del lines[only_line(lines, needle, label)]
    return "\n".join(lines)


def before_line(text, needle, statement, label):
    lines = text.split("\n")
    index = only_line(lines, needle, label)
    line = lines[index]
    lines.insert(index, line[:len(line) - len(line.lstrip(" "))] + statement)
    return "\n".join(lines)


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    missing = [name for name in REQUIRED if name not in functions]
    if missing:
        raise ValueError("This app.py is missing: " + ", ".join(missing) + ". Install the previous weight patch first.")
    if "_uw_live_weights" in functions:
        return source_text, False
    edits = []

    def rewrite(node, new_text):
        start, end = text.span(node)
        edits.append((start, end, text.out(new_text)))
        parsed = ast.parse(new_text).body[0]
        parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed

    rewrite(functions["_pw_link"], NEW_LINK)
    rewrite(functions["_pw_resolve"], NEW_RESOLVE)
    editor = functions["render_checklist_editor"]
    body = text.segment(editor)
    body = remove_line(body, "edit_horse_weight = st.number_input('Horse Weight (kg)'", "editor horse weight")
    body = remove_line(body, "edit_previous_weight = _pw_editor_previous_input(owner_id, entry)", "editor previous weight")
    body = remove_line(body, "edit_weight_change = st.number_input('Weight Change (kg) (optional)'", "editor weight change")
    body = before_line(body, "with st.form(f\"edit_checklist_form_{entry['id']}\"):",
                       "edit_horse_weight, edit_previous_weight, edit_weight_change = _uw_live_weights(owner_id, entry)",
                       "editor form")
    rewrite(editor, body)
    main = functions["main"]
    edits.append((text.starts[main.lineno - 1], text.starts[main.lineno - 1], text.out(UW_BLOCK.strip() + "\n\n\n")))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(UW_BLOCK).body

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<update-weight-and-update-behavior>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the weight update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Live weight fields in Checklist Review and automatic previous weight.")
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
        print("The weight update behavior is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-weight-update-{stamp}.bak")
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
