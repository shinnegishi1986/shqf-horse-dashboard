#!/usr/bin/env python3
# scripts/add-breeding-region.py
# Adds breeding region (産地): Breeding Regions menu page, region in Horse Templates, Race Checklist, checklist
# editor, the Horses page (typed new regions are registered automatically) and an optional filter in Search and Filter
# Checklists (also saved with saved filters and cleared by Clear All Filters).
# Run with Streamlit stopped: python scripts/add-breeding-region.py app.py   (a verified backup is made)
BR_BLOCK = r'''# BREEDING_REGION_V1
import functools as _br_functools


def _br_schema(conn):
    import sqlite3
    conn.execute("CREATE TABLE IF NOT EXISTS breeding_regions (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
                 "breeding_region_name TEXT NOT NULL, UNIQUE(owner_id, breeding_region_name))")
    conn.execute("CREATE TABLE IF NOT EXISTS horse_breeding_regions (owner_id INTEGER NOT NULL, horse_id INTEGER NOT NULL, "
                 "breeding_region_id INTEGER NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                 "PRIMARY KEY (owner_id, horse_id))")
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='horse_profile_templates'").fetchone():
        columns = {row[1] for row in conn.execute("PRAGMA table_info(horse_profile_templates)")}
        if "breeding_region_id" not in columns:
            try:
                conn.execute("ALTER TABLE horse_profile_templates ADD COLUMN breeding_region_id INTEGER")
            except sqlite3.OperationalError:
                columns = {row[1] for row in conn.execute("PRAGMA table_info(horse_profile_templates)")}
                if "breeding_region_id" not in columns:
                    raise


def _br_migrate():
    from contextlib import closing
    with closing(get_db_connection()) as conn, conn:
        _br_schema(conn)


def _br_names(owner_id):
    return [item["breeding_region_name"] for item in get_template_items("breeding_region", owner_id)]


def _br_horse_map(owner_id):
    from contextlib import closing
    with closing(get_db_connection()) as conn:
        rows = conn.execute(
            "SELECT hr.horse_id AS horse_id, hr.breeding_region_id AS region_id, br.breeding_region_name AS name "
            "FROM horse_breeding_regions hr JOIN breeding_regions br "
            "ON br.id = hr.breeding_region_id AND br.owner_id = hr.owner_id WHERE hr.owner_id = ?", (owner_id,)).fetchall()
    return {row["horse_id"]: (row["region_id"], row["name"]) for row in rows}


def _br_set(owner_id, horse_id, region_id):
    from contextlib import closing
    with closing(get_db_connection()) as conn, conn:
        if region_id is None:
            conn.execute("DELETE FROM horse_breeding_regions WHERE owner_id = ? AND horse_id = ?", (owner_id, horse_id))
        else:
            conn.execute(
                "INSERT INTO horse_breeding_regions (owner_id, horse_id, breeding_region_id) VALUES (?, ?, ?) "
                "ON CONFLICT(owner_id, horse_id) DO UPDATE SET breeding_region_id = excluded.breeding_region_id, "
                "updated_at = CURRENT_TIMESTAMP", (owner_id, horse_id, region_id))


def _br_save_horse_region(owner_id, horse_id, name):
    name = " ".join(str(name or "").split())
    if not name or owner_id is None or horse_id is None:
        return
    region_id = find_or_create_template_item("breeding_region", owner_id, name)
    if region_id is None:
        raise ValueError(f"Could not register the breeding region: {name}")
    _br_set(owner_id, horse_id, region_id)


def _br_enrich(function):
    @_br_functools.wraps(function)
    def wrapped(owner_id, *args, **kwargs):
        records = function(owner_id, *args, **kwargs)
        mapping = _br_horse_map(owner_id)
        for entry in records:
            region = mapping.get(entry.get("horse_id"))
            entry["breeding_region_id"] = region[0] if region else None
            entry["breeding_region_name"] = region[1] if region else ""
        return records
    return wrapped


def _br_filter_options(owner_id):
    items = get_template_items("breeding_region", owner_id)
    return [None] + [item["id"] for item in items], ["(No selection)"] + [item["breeding_region_name"] for item in items]


def _br_registration_input(owner_id, horse_name, key):
    horse = " ".join(str(horse_name or "").split())
    token = key + "_horse"
    if st.session_state.get(token) != horse.casefold():
        st.session_state[token] = horse.casefold()
        horse_id = find_template_item_id("horse", owner_id, horse) if horse else None
        saved = _br_horse_map(owner_id).get(horse_id) if horse_id is not None else None
        if saved and not st.session_state.get(key):
            st.session_state[key] = saved[1]
    return _ht_reference_input("Select Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=key)


def _br_wrap_add(function, region_name):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        result = function(*args, **kwargs)
        if isinstance(result, (tuple, list)) and result and result[0] is True:
            try:
                _br_save_horse_region(kwargs.get("owner_id"), kwargs.get("horse_id"), region_name)
            except Exception as error:
                st.warning(f"The checklist was saved, but the breeding region could not be saved: {error}")
        return result
    return wrapped


def _br_template_add_field(template_type, owner_id):
    if template_type != "horse":
        return
    _ht_reference_input("Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=f"br_tpl_add_{owner_id}")


def _br_template_edit_key(owner_id, item_id):
    saved = _br_horse_map(owner_id).get(item_id)
    return f"br_tpl_edit_{owner_id}_{item_id}_{saved[0] if saved else 0}", saved


def _br_template_edit_field(template_type, owner_id, item_id):
    if template_type != "horse":
        return
    key, saved = _br_template_edit_key(owner_id, item_id)
    if key not in st.session_state:
        st.session_state[key] = saved[1] if saved else None
    _ht_reference_input("Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=key)
    if saved:
        st.checkbox("Remove saved breeding region when I press Update", key=key + "_remove")


def _br_template_add(function):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        result = function(*args, **kwargs)
        template_type = args[0] if args else kwargs.get("template_type")
        owner_id = args[1] if len(args) > 1 else kwargs.get("owner_id")
        value = args[2] if len(args) > 2 else kwargs.get("value")
        if template_type == "horse" and isinstance(result, (tuple, list)) and result and result[0] is True:
            try:
                horse_id = find_template_item_id("horse", owner_id, value)
                _br_save_horse_region(owner_id, horse_id, st.session_state.get(f"br_tpl_add_{owner_id}"))
            except Exception as error:
                st.warning(f"The horse was added, but the breeding region could not be saved: {error}")
        return result
    return wrapped


def _br_template_update(function):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        template_type = args[0] if args else kwargs.get("template_type")
        item_id = args[1] if len(args) > 1 else kwargs.get("item_id")
        owner_id = args[2] if len(args) > 2 else kwargs.get("owner_id")
        key = _br_template_edit_key(owner_id, item_id)[0] if template_type == "horse" else None
        result = function(*args, **kwargs)
        if key and isinstance(result, (tuple, list)) and result and result[0] is True:
            try:
                if st.session_state.get(key + "_remove"):
                    _br_set(owner_id, item_id, None)
                else:
                    _br_save_horse_region(owner_id, item_id, st.session_state.get(key))
            except Exception as error:
                st.warning(f"The horse was updated, but the breeding region could not be saved: {error}")
        return result
    return wrapped


def _br_editor_input(owner_id, entry):
    key = _crf_key(owner_id, entry["id"], "breeding_region_id")
    if key not in st.session_state:
        saved = _br_horse_map(owner_id).get(entry.get("horse_id"))
        st.session_state[key] = saved[1] if saved else None
    return _ht_reference_input("Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=key)


def _br_editor_save(owner_id, entry_id, name):
    from contextlib import closing
    try:
        with closing(get_db_connection()) as conn:
            row = conn.execute("SELECT horse_id FROM checklists WHERE id = ? AND owner_id = ?", (entry_id, owner_id)).fetchone()
        _br_save_horse_region(owner_id, row["horse_id"] if row else None, name)
    except Exception as error:
        st.warning(f"The checklist was updated, but the breeding region could not be saved: {error}")
    st.session_state.pop(_crf_key(owner_id, entry_id, "breeding_region_id"), None)


def _br_ht_save(function):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        template_id = function(*args, **kwargs)
        try:
            from contextlib import closing
            owner_id = st.session_state.get("user_id")
            with closing(get_db_connection()) as conn:
                row = conn.execute("SELECT horse_id, breeding_region_id FROM horse_profile_templates WHERE id = ? AND owner_id = ?",
                                   (template_id, owner_id)).fetchone()
            if row and row["breeding_region_id"] is not None:
                _br_set(owner_id, row["horse_id"], row["breeding_region_id"])
        except Exception as error:
            st.warning(f"The template was saved, but the horse's breeding region could not be updated: {error}")
        return template_id
    return wrapped
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("main", "render_template_page", "render_race_checklist_page", "render_checklist_editor",
            "render_checklist_review_page", "get_filter_defaults", "collect_current_filter_data",
            "apply_saved_filter_to_session", "reset_filter_values", "build_summary_dataframe", "get_user_checklists",
            "_ht_save", "_ht_schema", "_bd_ht_field", "find_or_create_template_item", "get_template_items", "_crf_key")


class Text:
    def __init__(self, source):
        self.source = source
        self.newline = "\r\n" if "\r\n" in source else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", source)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def span(self, node, with_decorators=False):
        first = node.lineno
        if with_decorators and getattr(node, "decorator_list", None):
            first = min(first, min(d.lineno for d in node.decorator_list))
        last = node.end_lineno
        return self.starts[first - 1], self.starts[last - 1] + len(self.lines[last - 1])

    def segment(self, node):
        start, end = self.span(node)
        return self.source[start:end].replace("\r\n", "\n")

    def out(self, text):
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError(f"{label}: the expected code was not found exactly once. The app may differ from the expected version.")
    return text.replace(old, new, 1)


def after_line(text, needle, statement, label):
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        raise ValueError(f"{label}: the expected line was not found exactly once.")
    line = lines[hits[0]]
    indent = line[:len(line) - len(line.lstrip(" "))]
    lines.insert(hits[0] + 1, indent + statement)
    return "\n".join(lines)


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    missing = [name for name in REQUIRED if name not in functions]
    if missing:
        raise ValueError("This app.py is missing: " + ", ".join(missing) + ". Install the earlier patches first.")
    if "_br_schema" in functions:
        return source_text, False
    assigns = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            assigns[node.targets[0].id] = node
    for name in ("TEMPLATE_CONFIG", "_HT_FIELDS", "_BD_HT_TARGETS"):
        if name not in assigns:
            raise ValueError(f"{name} was not found.")

    edits = []

    def rewrite(node, new_text):
        start, end = text.span(node)
        edits.append((start, end, text.out(new_text)))
        parsed = ast.parse(new_text).body[0]
        if isinstance(node, ast.FunctionDef):
            parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed

    def function_edit(name, steps):
        node = functions[name]
        body = text.segment(node)
        for kind, a, b in steps:
            body = replace_once(body, a, b, name) if kind == "replace" else after_line(body, a, b, name)
        rewrite(node, body)

    def assign_edit(name, old, new):
        node = assigns[name]
        rewrite(node, replace_once(text.segment(node), old, new, name))

    assign_edit("TEMPLATE_CONFIG", '"stallion": ("stallions", "stallion_name"),',
                '"breeding_region": ("breeding_regions", "breeding_region_name"),\n    "stallion": ("stallions", "stallion_name"),')
    assign_edit("_HT_FIELDS", "'trainer': ('Trainer', 'trainers', 'trainer_name')}",
                "'trainer': ('Trainer', 'trainers', 'trainer_name'), "
                "'breeding_region': ('Breeding region (\u7523\u5730)', 'breeding_regions', 'breeding_region_name')}")
    assign_edit("_BD_HT_TARGETS", '"trainer_id": ("trainer", "trainer_name"),',
                '"trainer_id": ("trainer", "trainer_name"),\n    "breeding_region_id": ("breeding_region", "breeding_region_name"),')

    node = functions["_ht_schema"]
    rewrite(node, text.segment(node) + "\n    _br_schema(conn)")
    function_edit("_bd_ht_field", [("replace", '    if "breeding" in name or "farm" in name:',
                                    '    if "region" in name:\n        return "breeding_region_id"\n    if "breeding" in name or "farm" in name:')])
    function_edit("main", [
        ("replace", "    init_db()\n", "    init_db()\n    _br_migrate()\n"),
        ("replace", "'Breeding Farms', 'Stallions',", "'Breeding Farms', 'Breeding Regions', 'Stallions',"),
        ("replace", "    elif page == 'Stallions':",
         "    elif page == 'Breeding Regions':\n        render_template_page('breeding_region', 'Breeding Regions', 'Breeding Region Name (\u7523\u5730)')\n"
         "    elif page == 'Stallions':"),
    ])
    function_edit("render_template_page", [
        ("after", "_bd_template_add_birthday_field(template_type, owner_id)", "_br_template_add_field(template_type, owner_id)"),
        ("after", "_bd_template_birthday_field(template_type, owner_id, item['id'])",
         "_br_template_edit_field(template_type, owner_id, item['id'])"),
        ("replace", "_bd_template_add(add_template_item,", "_bd_template_add(_br_template_add(add_template_item),"),
        ("replace", "_bd_template_update(update_template_item,", "_bd_template_update(_br_template_update(update_template_item),"),
    ])
    function_edit("render_race_checklist_page", [
        ("after", "selected_breeding_farm_idx = _ht_reference_input(",
         "selected_breeding_region_idx = _br_registration_input(owner_id, selected_horse_idx, "
         "registration_key('selected_breeding_region_idx') + '_accept_name')"),
        ("replace", "'trainer': registration_key('selected_trainer_idx') + '_accept_name'})",
         "'trainer': registration_key('selected_trainer_idx') + '_accept_name', "
         "'breeding_region': registration_key('selected_breeding_region_idx') + '_accept_name'})"),
        ("replace", "'breeding_farm': registration_key('selected_breeding_farm_idx') + '_accept_name'})",
         "'breeding_farm': registration_key('selected_breeding_farm_idx') + '_accept_name', "
         "'breeding_region': registration_key('selected_breeding_region_idx') + '_accept_name'})"),
        ("replace", "_bd_add_checklist(add_checklist,", "_bd_add_checklist(_br_wrap_add(add_checklist, selected_breeding_region_idx),"),
    ])
    function_edit("render_checklist_editor", [
        ("after", "edit_breeding_farm_idx, cru_new_breeding_farm_id = _crf_reference(",
         "edit_breeding_region = _br_editor_input(owner_id, entry)"),
        ("after", "_bd_editor_save_birthday(owner_id, entry['id'], edit_birthday)",
         "_br_editor_save(owner_id, entry['id'], edit_breeding_region)"),
    ])
    function_edit("render_checklist_review_page", [
        ("after", "rf_first_class_id = render_filter_selectbox(",
         "br_first_region_id = render_filter_selectbox('Filter by Breeding Region (\u7523\u5730)', owner_id, "
         "'breeding_region_id', *_br_filter_options(owner_id))"),
        ("replace", "'race_class_id': rf_first_class_id}", "'race_class_id': rf_first_class_id, 'breeding_region_id': br_first_region_id}"),
    ])
    function_edit("get_filter_defaults", [("replace", "'race_class_id': None}", "'race_class_id': None, 'breeding_region_id': None}")])
    function_edit("collect_current_filter_data", [("replace", "'race_class_id': get_value('race_class_id', None)}",
                                                   "'race_class_id': get_value('race_class_id', None), "
                                                   "'breeding_region_id': get_value('breeding_region_id', None)}")])
    function_edit("apply_saved_filter_to_session", [("after", "set_value('race_class_id', filter_data.get('race_class_id'))",
                                                     "set_value('breeding_region_id', filter_data.get('breeding_region_id'))")])
    function_edit("reset_filter_values", [("replace", "'race_class_id']", "'race_class_id', 'breeding_region_id']")])
    function_edit("build_summary_dataframe", [("replace", "'Breeding Farm': entry.get('breeding_farm_name') or '',",
                                               "'Breeding Farm': entry.get('breeding_farm_name') or '', "
                                               "'Breeding Region': entry.get('breeding_region_name') or '',")])

    checklists = functions["get_user_checklists"]
    decorated_start = text.span(checklists, with_decorators=True)[0]
    block_nodes = ast.parse(BR_BLOCK).body
    edits.append((decorated_start, decorated_start, text.out(BR_BLOCK.strip() + "\n\n\n@_br_enrich\n")))
    decorator = ast.parse("@_br_enrich\ndef _x(): pass").body[0].decorator_list[0]
    checklists.decorator_list.insert(0, decorator)
    tree.body[tree.body.index(checklists):tree.body.index(checklists)] = block_nodes

    ht_save = functions["_ht_save"]
    if ht_save.decorator_list:
        raise ValueError("_ht_save already has decorators.")
    edits.append((text.starts[ht_save.lineno - 1], text.starts[ht_save.lineno - 1], text.out("@_br_ht_save\n")))
    ht_save.decorator_list.insert(0, ast.parse("@_br_ht_save\ndef _x(): pass").body[0].decorator_list[0])

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<add-breeding-region>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the breeding region update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add breeding region (\u7523\u5730) to the horse checklist app.")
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
        print("Breeding region is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-breeding-region-{stamp}.bak")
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
    print("Restart Streamlit to apply the change. Your database is migrated automatically on start.")


if __name__ == "__main__":
    main()
