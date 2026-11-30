#!/usr/bin/env python3
# scripts/make-changes-20261201.py
# Stop Streamlit before running: python scripts/make-changes-20261201.py app.py
# Requires the prior Checklist Review prize-chart patches. Creates a verified app.py backup.
# Does not modify database records or schema.
RUNTIME = r'''
# RACE_CHECKLIST_PREVIOUS_RECORD_V1

def _plr_latest_record(owner_id, horse_name, race_date):
    from contextlib import closing
    from datetime import datetime

    horse_id = find_template_item_id("horse", owner_id, horse_name)
    if horse_id is None or race_date is None:
        return None

    with closing(get_db_connection()) as conn:
        rows = conn.execute(
            "SELECT c.id, c.date_of_race, c.distance, "
            "jockeys.jockey_name AS jockey_name, "
            "venues.venue_name AS venue_name "
            "FROM checklists c "
            "LEFT JOIN jockeys ON jockeys.id = c.jockey_id "
            "AND jockeys.owner_id = c.owner_id "
            "LEFT JOIN venues ON venues.id = c.venue_id "
            "AND venues.owner_id = c.owner_id "
            "WHERE c.owner_id = ? AND c.horse_id = ?",
            (owner_id, horse_id),
        ).fetchall()

    latest = None
    for row in rows:
        day = parse_race_date(row["date_of_race"])
        if isinstance(day, datetime):
            day = day.date()
        if day is None or day >= race_date:
            continue
        rank = (day, row["id"])
        if latest is None or rank > latest[0]:
            latest = (rank, row, day)

    if latest is None:
        return None

    _, row, day = latest
    distance = row["distance"]
    try:
        distance = int(distance) if distance is not None else None
    except (TypeError, ValueError, OverflowError):
        distance = None

    return {
        "id": row["id"],
        "date": day,
        "distance": distance,
        "jockey": clean_text(row["jockey_name"]),
        "venue": clean_text(row["venue_name"]),
    }


def _plr_apply(owner_id, horse_name, keys, state_key):
    from datetime import date

    race_date = st.session_state.get(keys["race_date"], date.today())
    record = _plr_latest_record(owner_id, horse_name, race_date)

    if record is None:
        st.session_state[state_key + "_message"] = (
            "No earlier record is available for this horse "
            "and race date."
        )
        return

    loaded = []

    for field, label in (("jockey", "previous jockey"), ("venue", "previous venue")):
        value = record[field]
        if value:
            st.session_state[keys[field]] = value
            new_name_key = keys[field] + "_new_name"
            if new_name_key in st.session_state:
                st.session_state[new_name_key] = ""
            loaded.append(label)

    if record["distance"] is not None and 1 <= record["distance"] <= 5000:
        st.session_state[keys["distance"]] = record["distance"]
        loaded.append("previous distance")

    if date(1980, 1, 1) <= record["date"] <= date(2100, 12, 31):
        st.session_state[keys["date"]] = record["date"]
        loaded.append("previous race date")

    st.session_state[state_key] = "applied"
    st.session_state[state_key + "_message"] = (
        "Loaded from the horse's latest earlier record ("
        + record["date"].isoformat()
        + "): "
        + ", ".join(loaded)
        + ". Missing source values were left unchanged."
    )


def _plr_decline(state_key):
    st.session_state[state_key] = "declined"


def _plr_previous_record_prompt(owner_id, horse_name, keys):
    from datetime import date

    horse_name = clean_text(horse_name)
    if not horse_name:
        return

    race_date = st.session_state.get(keys["race_date"], date.today())
    record = _plr_latest_record(owner_id, horse_name, race_date)
    if record is None:
        return

    state_key = f"plr_{keys['date']}_{horse_name.casefold()}"
    choice = st.session_state.get(state_key)
    message = st.session_state.pop(state_key + "_message", None)

    if choice == "declined":
        return

    with st.container(border=True):
        if choice == "applied":
            st.success(message or "Previous race details were loaded.")
            return

        if message:
            st.warning(message)

        details = [record["date"].isoformat()]
        if record["jockey"]:
            details.append(f"Jockey: {record['jockey']}")
        if record["venue"]:
            details.append(f"Venue: {record['venue']}")
        if record["distance"] is not None:
            details.append(f"Distance: {record['distance']} m")

        st.write(
            f"**{horse_name}** has an earlier record. "
            "Use the latest one as this race's previous race?"
        )
        st.caption(" · ".join(details))

        yes_column, no_column = st.columns(2)
        with yes_column:
            st.button(
                "Use latest record",
                key=state_key + "_use",
                type="primary",
                width="stretch",
                on_click=_plr_apply,
                args=(owner_id, horse_name, keys, state_key),
            )
        with no_column:
            st.button(
                "Not now",
                key=state_key + "_decline",
                width="stretch",
                on_click=_plr_decline,
                args=(state_key,),
            )
'''

import argparse
import ast
import copy
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

MARKER = "# RACE_CHECKLIST_PREVIOUS_RECORD_V1"


def function(tree, name):
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(found) != 1:
        raise ValueError(f"Expected one {name}; found {len(found)}.")
    return found[0]


def start_line(node):
    return min([node.lineno]+[d.lineno for d in node.decorator_list])-1


def call_name(statement):
    if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
        func = statement.value.func
        return func.id if isinstance(func, ast.Name) else None
    return None


def move_prize_checkbox(review):
    weight = [i for i, s in enumerate(review.body) if call_name(s) == "render_review_weight_standard_distribution"]
    trend = [i for i, s in enumerate(review.body) if call_name(s) == "_crp_render_trend"]
    if len(weight) != 1:
        raise ValueError("Cannot uniquely identify the top-three weight distribution call.")
    if len(trend) != 1:
        raise ValueError("Cannot uniquely identify the Prize over time call. Install the earlier Checklist Review prize-chart patches first.")
    if trend[0] == weight[0]+1:
        return False
    statement = review.body.pop(trend[0])
    weight_index = review.body.index(next(s for s in review.body if call_name(s) == "render_review_weight_standard_distribution"))
    review.body.insert(weight_index+1, statement)
    return True


def call_key(call):
    keys = [k.value for k in call.keywords if k.arg == "key"]
    return keys[0] if len(keys) == 1 else None


def assignment_call(race, name):
    matches = [n.value for n in ast.walk(race) if isinstance(n, ast.Assign)
               and isinstance(n.value, ast.Call)
               and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    if len(matches) != 1:
        raise ValueError(f"Cannot uniquely identify {name} in Race Checklist.")
    return matches[0]


def body_containing(root, target):
    for node in ast.walk(root):
        for field in ("body", "orelse", "finalbody"):
            statements = getattr(node, field, None)
            if isinstance(statements, list) and any(s is target for s in statements):
                return statements
    raise ValueError("Cannot place the previous-record prompt.")


def patch_race(race):
    names = {
        "horse": "selected_horse_idx",
        "jockey": "selected_previous_jockey_idx",
        "venue": "selected_previous_venue_idx",
        "distance": "previous_distance",
        "date": "previous_race_date",
        "race_date": "date_of_race",
    }
    calls = {field: assignment_call(race, variable) for field, variable in names.items()}
    keys = {}
    for field, call in calls.items():
        key = call_key(call)
        if key is None:
            raise ValueError(f"Cannot identify the widget key for {field}.")
        keys[field] = copy.deepcopy(key)
    distance = calls["distance"]
    if isinstance(distance.func, ast.Attribute) and ast.unparse(distance.func) == "st.number_input":
        distance.args.insert(0, distance.func)
        distance.func = ast.Name(id="_rf_seeded_widget", ctx=ast.Load())
    elif not (isinstance(distance.func, ast.Name) and distance.func.id == "_rf_seeded_widget"):
        raise ValueError("Unexpected previous-distance widget; refusing an unsafe patch.")
    assignment = next(n for n in ast.walk(race) if isinstance(n, ast.Assign) and n.value is calls["horse"])
    statements = body_containing(race, assignment)
    prompt = ast.Expr(value=ast.Call(
        func=ast.Name(id="_plr_previous_record_prompt", ctx=ast.Load()),
        args=[ast.Name(id="owner_id", ctx=ast.Load()), ast.Name(id="selected_horse_idx", ctx=ast.Load()),
              ast.Dict(keys=[ast.Constant(value=k) for k in keys if k != "horse"],
                       values=[v for k, v in keys.items() if k != "horse"])],
        keywords=[],
    ))
    statements.insert(statements.index(assignment)+1, prompt)


def patch_source(source):
    tree = ast.parse(source)
    review = function(tree, "render_checklist_review_page")
    race = function(tree, "render_race_checklist_page")
    changed_review = move_prize_checkbox(review)
    existing = {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("_plr_")}
    expected = {"_plr_latest_record", "_plr_apply", "_plr_decline", "_plr_previous_record_prompt"}
    if existing and existing != expected:
        raise ValueError("Conflicting or incomplete previous-record helpers already exist.")
    helpers_installed = bool(existing)
    if not helpers_installed:
        for name in ("get_db_connection", "find_template_item_id", "parse_race_date", "clean_text", "_rf_seeded_widget"):
            function(tree, name)
        patch_race(race)
    if helpers_installed and not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_plr_previous_record_prompt" for n in ast.walk(race)):
        raise ValueError("Previous-record helpers exist without the Race Checklist prompt.")
    if not changed_review and helpers_installed:
        return source, False
    edits = []
    if changed_review:
        ast.fix_missing_locations(review)
        edits.append((start_line(review), review.end_lineno, ast.unparse(review)+"\n\n"))
    if not helpers_installed:
        helpers = ast.parse(RUNTIME).body
        ast.fix_missing_locations(race)
        tree.body[tree.body.index(race):tree.body.index(race)] = helpers
        edits.append((start_line(race), race.end_lineno, RUNTIME.strip()+"\n\n"+ast.unparse(race)+"\n\n"))
    edits.sort()
    if any(right[0] < left[1] for left, right in zip(edits, edits[1:])):
        raise ValueError("Overlapping source edits.")
    lines = source.splitlines(keepends=True)
    for begin, end, text in reversed(edits):
        lines[begin:end] = [text]
    updated = "".join(lines)
    compile(updated, "<make-changes-20261201>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the intended updates.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Move Prize over time and add previous-record prompt to Race Checklist.")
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
        print("The 20261201 changes are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-changes-20261201-{stamp}.bak")
    temporary = None
    try:
        if app.read_bytes() != original:
            raise RuntimeError("Application changed during validation. Retry.")
        shutil.copy2(app, backup)
        if backup.read_bytes() != original:
            raise RuntimeError("Source backup verification failed.")
        encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        with tempfile.NamedTemporaryFile(mode="w", encoding=encoding, newline="\n", dir=app.parent,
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
    print("Show prize over time now appears directly after the top-three weight distribution control.")
    print("Race Checklist asks before loading a selected horse's latest earlier record as previous race data.")
    print("Database records and schema were not changed.")
    print("Restart Streamlit and test with a horse that has an earlier checklist.")


if __name__ == "__main__":
    main()
