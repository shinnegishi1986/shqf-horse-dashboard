#!/usr/bin/env python3
# scripts/batch-update-race-template.py
#
# Requires the race template editor (Race Templates > Edit or Delete Race Templates) already in app.py.
# When a race template is saved with changes, every horse record that uses it is updated in the same database
# transaction. A horse record "uses" a template when it has the template's original race name, race date and
# program number (the template's unique key). The matching records receive the template's new race name, date,
# program number, distance, number of horses, race class and venue; days since previous race is recalculated
# when the date changes.
# If a horse already has another record on the new date, nothing is changed (template and horse records)
# and the page names the horses that block the change. The success message shows how many horse records changed.
#
# Stop Streamlit before running: python scripts/batch-update-race-template.py app.py
# Creates a verified timestamped app.py backup. Existing data is only changed later, when you save a template.
NEW_CAPTION = 'Saving also updates every horse record that uses this template (same race name, date and program number): race name, date, program number, distance, number of horses, race class and venue.'
RTB_FN = r'''# BATCH_UPDATE_RACE_TEMPLATE_V1
def _rtb_apply(conn, owner_id, expected, race_name_id, race_date, program, distance, horses, class_id, venue_id):
    old_date = parse_race_date(expected.get("race_date"))
    new_date = race_date.isoformat()
    st.session_state[f"rtb_count_{owner_id}"] = 0
    if old_date is None:
        return 0
    candidates = conn.execute(
        "SELECT id, horse_id, date_of_race, previous_race_date, interval_days FROM checklists "
        "WHERE owner_id=? AND race_name_id=? AND program_number=?",
        (owner_id, expected.get("race_name_id"), expected.get("program_number")),
    ).fetchall()
    matched = [row for row in candidates if parse_race_date(row["date_of_race"]) == old_date]
    if not matched:
        return 0
    date_changed = old_date.isoformat() != new_date
    if date_changed:
        matched_ids = {row["id"] for row in matched}
        blocked = []
        for horse_id in {row["horse_id"] for row in matched if row["horse_id"] is not None}:
            others = conn.execute(
                "SELECT id, date_of_race FROM checklists WHERE owner_id=? AND horse_id=?", (owner_id, horse_id)
            ).fetchall()
            if any(other["id"] not in matched_ids and parse_race_date(other["date_of_race"]) == race_date
                   for other in others):
                found = conn.execute("SELECT horse_name FROM horses WHERE owner_id=? AND id=?", (owner_id, horse_id)).fetchone()
                blocked.append(found["horse_name"] if found else f"horse #{horse_id}")
        if blocked:
            raise ValueError(
                f"These horses already have a record on {new_date}: {', '.join(sorted(blocked))}. "
                "No template or horse record was changed."
            )
    for row in matched:
        interval = calculate_interval_days(new_date, row["previous_race_date"]) if date_changed else row["interval_days"]
        conn.execute(
            "UPDATE checklists SET race_name_id=?, date_of_race=?, program_number=?, distance=?, number_of_horses=?, "
            "race_class_id=?, venue_id=?, interval_days=? WHERE owner_id=? AND id=?",
            (race_name_id, new_date, int(program), int(distance), int(horses), class_id, venue_id, interval, owner_id, row["id"]),
        )
    st.session_state[f"rtb_count_{owner_id}"] = len(matched)
    return len(matched)


def _rtb_notice(owner_id):
    count = st.session_state.pop(f"rtb_count_{owner_id}", 0)
    if not count:
        return " No horse records used this template."
    return f" {count} horse record(s) using this template were updated as well."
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
        return (position, position, prefix + self.indent(statement.lineno) + text + eol)

    def block(self, text):
        return self.text_of(text, 3)


def containing_list(parent, statement):
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in ("_rt_update", "_rt_manage", "parse_race_date", "calculate_interval_days"):
        if name not in functions:
            raise ValueError(f"The race template editor ({name}) was not found. Install the race template scripts first.")
    if "_rtb_apply" in functions:
        return source_text, False
    edits = []

    update = functions["_rt_update"]
    parents = {c: p for p in ast.walk(update) for c in ast.iter_child_nodes(p)}
    commits = [n for n in ast.walk(update) if isinstance(n, ast.Expr) and ast.unparse(n) == "conn.commit()"]
    if len(commits) != 1:
        raise ValueError("The template save transaction was not recognized.")
    commit = commits[0]
    call = "_rtb_apply(conn, owner_id, expected, race_name_id, race_date, program, distance, horses, class_id, venue_id)"
    body = containing_list(parents[commit], commit)
    body.insert(body.index(commit), ast.parse(call).body[0])
    line_start = source.starts[commit.lineno - 1]
    edits.append((line_start, line_start, source.indent(commit.lineno) + call + source.eol(commit.lineno)))

    manage = functions["_rt_manage"]
    manage_parents = {c: p for p in ast.walk(manage) for c in ast.iter_child_nodes(p)}
    phrase = "Existing checklist records are not changed."
    captions = [n for n in ast.walk(manage) if isinstance(n, ast.Constant) and isinstance(n.value, str) and phrase in n.value]
    if len(captions) != 1:
        raise ValueError("The template editor caption was not recognized.")
    node = captions[0]
    lines_text = "".join(source.lines[node.lineno - 1:node.end_lineno])
    if lines_text.count(phrase) != 1:
        raise ValueError("The template editor caption was not recognized.")
    edits.append((source.starts[node.lineno - 1], source.line_end(node), lines_text.replace(phrase, NEW_CAPTION)))
    node.value = node.value.replace(phrase, NEW_CAPTION)

    notices = [n for n in ast.walk(manage) if isinstance(n, ast.Assign) and "rt_notice_" in ast.unparse(n)
               and "updated." in ast.unparse(n.value)]
    if len(notices) != 1:
        raise ValueError("The template update notice was not recognized.")
    notice = notices[0]
    notice_text = "st.session_state[f'rt_notice_{owner_id}'] += _rtb_notice(owner_id)"
    items = containing_list(manage_parents[notice], notice)
    items.insert(items.index(notice) + 1, ast.parse(notice_text).body[0])
    edits.append(source.insert_after(notice, notice_text))

    edits.append((source.starts[update.lineno - 1], source.starts[update.lineno - 1], source.block(RTB_FN)))
    tree.body[tree.body.index(update):tree.body.index(update)] = ast.parse(RTB_FN).body

    updated = source_text
    for start, end, text in sorted(edits, key=lambda item: (item[0], item[1]), reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<batch-update-race-template>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the race template update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Saving a race template also updates every horse record that uses it.")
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
        print("The batch race template update is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-batch-template-update-{stamp}.bak")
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
