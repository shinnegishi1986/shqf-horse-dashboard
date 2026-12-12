#!/usr/bin/env python3
# scripts/fix-birthday-input.py
#
# Requires scripts/add-birthday-in-horse-templates.py.
# Fixes the Horse Templates birthday being empty after Save template.
# Cause: the birthday field's widget key contained the horse name. Inside the template form the name only changes
# when the form is submitted, so the typed birthday belonged to a different (older) widget and was lost.
# The key now comes from the form's own horse field key, which stays the same. Also applies the birthday again
# after the page finishes (same run) and keeps it pending for a few runs if the horse is created later.
#
# Stop Streamlit before running: python scripts/fix-birthday-input.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
HELPERS = r'''# EDITOR_BIRTHDAY_V1
def _bd_editor_birthday_input(owner_id, entry, race_date):
    from datetime import date
    entry_id = entry["id"]
    key = f"bd_edit_birthday_{owner_id}_{entry_id}"
    if key not in st.session_state:
        name = st.session_state.get(_crf_key(owner_id, entry_id, "horse_id"))
        name = " ".join(str(name or "").split())
        horse_id = find_template_item_id("horse", owner_id, name) if name else entry.get("horse_id")
        mapper = globals().get("_bd_birthday_map_cached")
        birthdays = mapper(owner_id) if callable(mapper) else None
        saved = (birthdays.get(horse_id) if birthdays is not None else _bd_get(owner_id, horse_id)) if horse_id is not None else None
        st.session_state[key] = saved if saved is not None and saved <= date.today() else None
    birthday = st.date_input(
        "Horse Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Saved to the horse when you click Update Checklist. Change it here to correct the birthday later.",
    )
    if birthday is None:
        st.caption("Enter a birthday to calculate days since birthday on race day.")
    elif race_date is None:
        st.caption("Choose the race date to calculate days since birthday.")
    elif birthday > race_date:
        st.error("Horse birthday is after the race date.")
    else:
        st.caption("Days since birthday on race day: " + _bd_age_text((race_date - birthday).days)
                   + " (recalculated when you press Update Checklist)")
    return birthday


def _bd_editor_save_birthday(owner_id, entry_id, birthday):
    from contextlib import closing
    key = f"bd_edit_birthday_{owner_id}_{entry_id}"
    try:
        if birthday is not None:
            with closing(get_db_connection()) as conn:
                row = conn.execute("SELECT horse_id FROM checklists WHERE id = ? AND owner_id = ?", (entry_id, owner_id)).fetchone()
            horse_id = row["horse_id"] if row else None
            if horse_id is not None and _bd_get(owner_id, horse_id) != birthday:
                _bd_set(owner_id, horse_id, birthday)
    except Exception as error:
        st.warning(f"The checklist was updated, but the horse birthday could not be saved: {error}")
    try:
        st.session_state.pop(key, None)
    except Exception:
        pass
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_get", "_bd_set", "_bd_age_text", "render_checklist_editor", "_crf_key"}


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def insert_after(self, statement, text):
        eol = self.eol(statement.end_lineno)
        prefix = "" if self.lines[statement.end_lineno - 1].endswith(("\n", "\r")) else eol
        position = self.line_end(statement)
        indent = self.indent(statement.lineno)
        return (position, position, prefix + "".join(indent + part + eol for part in text.splitlines()))

    def insert_before(self, statement, text):
        position = self.starts[statement.lineno - 1]
        eol = self.eol(statement.lineno)
        indent = self.indent(statement.lineno)
        return (position, position, "".join(indent + part + eol for part in text.splitlines()))

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3


def parent_map(tree):
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


def body_list(parents, statement):
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def assigned(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if not PREREQUISITES <= set(functions):
        raise ValueError("Run scripts/add-birthday.py first.")
    if "_bd_editor_birthday_input" in functions:
        return source_text, False
    editor = functions["render_checklist_editor"]
    previews = assigned(editor, "edit_interval_days_preview")
    snapshots = assigned(editor, "_review_update_filter_snapshot")
    updates = [n for n in ast.walk(editor) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
               and isinstance(n.value.func, ast.Name) and n.value.func.id == "update_checklist"]
    if len(previews) != 1 or len(snapshots) != 1 or len(updates) != 1 or not assigned(editor, "edit_date"):
        raise ValueError("The checklist editor was not recognized.")
    preview, snapshot, update = previews[0], snapshots[0], updates[0]
    siblings = body_list(parents, preview)
    position = siblings.index(preview)
    anchor = siblings[position + 1] if position + 1 < len(siblings) and isinstance(siblings[position + 1], ast.If) else preview
    field = "edit_birthday = _bd_editor_birthday_input(owner_id, entry, edit_date)"
    check = ("if edit_birthday is not None and edit_birthday > edit_date:\n"
             "    st.error('Horse birthday cannot be after the race date.')\n"
             "    return")
    update_siblings = body_list(parents, update)
    after_update = update_siblings[update_siblings.index(update) + 1:]
    success = next((s for s in after_update if isinstance(s, ast.If) and isinstance(s.test, ast.Name) and s.test.id == "success"), None)
    if success is None:
        raise ValueError("The Update Checklist success branch was not found.")
    save = "_bd_editor_save_birthday(owner_id, entry['id'], edit_birthday)"
    edits = [
        source.insert_after(anchor, field),
        source.insert_before(snapshot, check),
        source.insert_before(success.body[0], save),
    ]
    siblings.insert(siblings.index(anchor) + 1, ast.parse(field).body[0])
    snapshot_siblings = body_list(parents, snapshot)
    snapshot_siblings.insert(snapshot_siblings.index(snapshot), ast.parse(check).body[0])
    success.body.insert(0, ast.parse(save).body[0])
    main = functions.get("main")
    helper = ast.parse(HELPERS).body
    target = main if main is not None else editor
    edits.append((source.starts[target.lineno - 1], source.starts[target.lineno - 1], source.block(HELPERS)))
    tree.body[tree.body.index(target):tree.body.index(target)] = helper
    updated = source_text
    for start, end, text in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<fix-birthday-in-checklist-review>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the checklist editor birthday update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add Horse Birthday and days since birthday to the Checklist Review editor.")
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
        print("The checklist editor birthday field is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-editor-birthday-{stamp}.bak")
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
