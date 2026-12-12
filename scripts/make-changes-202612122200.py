#!/usr/bin/env python3
# scripts/make-changes-202612122200.py
#
# Requires scripts/add-birthday.py, scripts/fix-birthday-and-search-criteria.py and scripts/fix-inputs20261212.py.
#   1. Clear All Filters now also clears every "Use From value as To value" check and the days-since-birthday range.
#   2. "Use From value as To value" added to the Weight Change filter (first and second filter), side by side
#      with "Apply Weight Change Filter".
#   3. Checklist editor: one checkbox "Use a horse template or race template" reveals both template loaders.
#      Nothing is queried until it is checked, so search speed is unchanged.
#   4. Faster days-since-birthday search: no per-checklist copying, cached birthday map, memoized date parsing.
#
# Stop Streamlit before running: python scripts/make-changes-202612122200.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
PERF_FNS = r'''# BIRTHDAY_SEARCH_PERFORMANCE_V1
def _bd_birthday_map_cached(owner_id):
    from contextlib import closing
    with closing(_bd_connect()) as conn:
        stamp = tuple(conn.execute(
            "SELECT COUNT(*), COALESCE(MAX(updated_at), ''), COALESCE(SUM(CAST(REPLACE(birthday, '-', '') AS INTEGER)), 0) "
            "FROM horse_birthdays WHERE owner_id = ?", (owner_id,)).fetchone())
    key = f"bd_map_cache_{owner_id}"
    cached = st.session_state.get(key)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    mapping = _bd_map(owner_id)
    st.session_state[key] = (stamp, mapping)
    return mapping


def _bd_reset_search_options(owner_id, scope):
    names = [f"{scope}_{field}" for field in ("bracket", "horse", "weight", "weight_change")]
    if scope == "first":
        names.append("birthday_days")
    for name in names:
        try:
            st.session_state[_bd_exact_key(owner_id, name)] = False
        except Exception:
            pass
    if scope == "first":
        for widget, stored in _bd_age_state(owner_id).values():
            st.session_state[stored] = None
            try:
                st.session_state[widget] = False if "exact" in widget else None
            except Exception:
                pass
        st.session_state.pop(f"bd_age_summary_{owner_id}", None)
'''
CONTROLS_NEW = r'''def _bd_review_filter_controls(owner_id):
    state = _bd_age_state(owner_id)
    for widget, stored in state.values():
        if widget not in st.session_state and st.session_state.get(stored) is not None:
            st.session_state[widget] = st.session_state[stored]
    st.markdown("**Days Since Horse Birthday (on race day)**")
    exact = _bd_exact_checkbox(owner_id, "birthday_days")
    minimum = st.number_input("From Days Since Birthday", min_value=0, max_value=36500, value=None, step=1,
                              placeholder="Example: 567", key=state["from"][0])
    maximum = st.number_input("To Days Since Birthday", min_value=0, max_value=36500, value=None, step=1,
                              placeholder="Example: 765", key=state["to"][0], disabled=exact)
    st.session_state[state["from"][1]] = minimum
    st.session_state[state["to"][1]] = maximum
    st.session_state[state["exact"][1]] = exact
    summary = st.session_state.get(f"bd_age_summary_{owner_id}")
    if summary is not None and summary[3]:
        matched, total, unknown, _ = summary
        st.caption(f"{matched} of {total} checklists match. {unknown} without a usable birthday are excluded. "
                   "This range applies to the first and second filter.")
    else:
        st.caption("Leave both fields empty to show all checklists.")
'''
REVIEW_NEW = r'''def _bd_review_checklists(owner_id, checklists, show_controls=True):
    if show_controls:
        with st.expander("🎂 Days since horse birthday (on race day)", expanded=True):
            _bd_review_filter_controls(owner_id)
    minimum, maximum = _bd_age_range(owner_id)
    total = len(checklists)
    summary_key = f"bd_age_summary_{owner_id}"
    if minimum is None and maximum is None:
        st.session_state[summary_key] = (total, total, 0, False)
        return checklists
    if minimum is not None and maximum is not None and minimum > maximum:
        st.warning("Days since birthday: From is greater than To, so no checklist can match.")
        st.session_state[summary_key] = (0, total, 0, True)
        return []
    birthdays = _bd_birthday_map_cached(owner_id)
    low = minimum if minimum is not None else 0
    high = maximum if maximum is not None else 10 ** 9
    parsed = {}
    matched = []
    unknown = 0
    born_for = birthdays.get
    for item in checklists:
        born = born_for(item.get("horse_id"))
        if born is None:
            unknown += 1
            continue
        raw = item.get("date_of_race")
        if raw in parsed:
            race = parsed[raw]
        else:
            race = parsed[raw] = _bd_parse(raw)
        if race is None or race < born:
            unknown += 1
            continue
        if low <= (race - born).days <= high:
            matched.append(item)
    st.session_state[summary_key] = (len(matched), total, unknown, True)
    return matched
'''
EDITOR_FNS = r'''# EDITOR_TEMPLATE_LOADERS_V1
_BD_HT_TARGETS = {
    "horse_id": ("horse", "horse_name"),
    "horse_owner_id": ("horse_owner", "horse_owner_name"),
    "breeding_farm_id": ("breeding_farm", "breeding_farm_name"),
    "stallion_id": ("stallion", "stallion_name"),
    "broodmare_sire_id": ("stallion", "stallion_name"),
    "trainer_id": ("trainer", "trainer_name"),
}


def _bd_ht_field(column):
    name = str(column).casefold()
    if name in ("id", "owner_id") or name.endswith("_at"):
        return None
    if "broodmare" in name or "dam_sire" in name:
        return "broodmare_sire_id"
    if "breeding" in name or "farm" in name:
        return "breeding_farm_id"
    if "trainer" in name:
        return "trainer_id"
    if "stallion" in name:
        return "stallion_id"
    if "horse" in name and "owner" in name:
        return "horse_owner_id"
    if name in ("horse", "horse_id", "horse_name"):
        return "horse_id"
    if "owner" in name:
        return "horse_owner_id"
    return None


def _bd_ht_discover(conn):
    best = None
    for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
        lowered = table.casefold()
        if "horse" not in lowered or "template" not in lowered or "race" in lowered:
            continue
        columns = [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")').fetchall()]
        mapping = {}
        for column in columns:
            field = _bd_ht_field(column)
            if field and field not in mapping:
                mapping[field] = column
        if "horse_id" in mapping and (best is None or len(mapping) > len(best[2])):
            label = next((c for c in columns if c.casefold() in ("template_name", "name", "title", "label")), None)
            best = (table, "owner_id" if "owner_id" in columns else None, mapping, label)
    return best


def _bd_ht_templates(owner_id):
    from contextlib import closing
    with closing(get_db_connection()) as conn:
        found = _bd_ht_discover(conn)
        if found is None:
            return None, []
        table, owner_column, mapping, label_column = found
        sql = f'SELECT * FROM "{table}"'
        params = ()
        if owner_column:
            sql += f' WHERE "{owner_column}" = ?'
            params = (owner_id,)
        rows = [dict(row) for row in conn.execute(sql, params).fetchall()]
    names = {}
    for field, (kind, name_column) in _BD_HT_TARGETS.items():
        if kind not in names:
            names[kind] = {item["id"]: str(item[name_column]).strip() for item in get_template_items(kind, owner_id)}
    templates = []
    for row in rows:
        resolved = {}
        for field, column in mapping.items():
            value = row.get(column)
            kind = _BD_HT_TARGETS[field][0]
            if value is None or value == "":
                continue
            if str(column).casefold().endswith("_id") or isinstance(value, int):
                resolved[field] = names.get(kind, {}).get(value)
            else:
                resolved[field] = str(value).strip()
        resolved = {field: name for field, name in resolved.items() if name}
        if "horse_id" not in resolved:
            continue
        title = str(row.get(label_column) or "").strip() if label_column else ""
        label = title or resolved["horse_id"]
        extras = [resolved[f] for f in ("trainer_id", "horse_owner_id") if f in resolved]
        if extras:
            label += " — " + ", ".join(extras)
        templates.append({"id": row.get("id", len(templates)), "label": label, "values": resolved})
    return table, templates


def _bd_horse_template_load(owner_id, entry_id, label_by_id_key):
    flash = f"bd_editor_tpl_notice_{owner_id}_{entry_id}"
    try:
        _, templates = _bd_ht_templates(owner_id)
        chosen = st.session_state.get(label_by_id_key)
        template = next((t for t in templates if t["id"] == chosen), None)
        if template is None:
            raise ValueError("The horse template is unavailable. Select it again.")
        for field, name in template["values"].items():
            st.session_state[_crf_key(owner_id, entry_id, field)] = name
        st.session_state[flash] = f"Loaded horse template: {template['label']}. Click Update Checklist to save."
    except Exception as error:
        st.session_state[flash] = f"Could not load the horse template: {error}"


def _bd_horse_template_loader(owner_id, entry):
    entry_id = entry["id"]
    notice = st.session_state.pop(f"bd_editor_tpl_notice_{owner_id}_{entry_id}", None)
    if notice:
        st.info(notice)
    table, templates = _bd_ht_templates(owner_id)
    with st.expander("Load Horse Template into This Checklist", expanded=False):
        if table is None:
            st.info("The horse template storage was not recognized in the database.")
            return
        if not templates:
            st.info("Create a horse template first.")
            return
        choice_key = f"bd_editor_tpl_choice_{owner_id}_{entry_id}"
        st.selectbox("Horse template", [t["id"] for t in templates], index=None, key=choice_key,
                     format_func=lambda value: next((t["label"] for t in templates if t["id"] == value), str(value)),
                     placeholder="Select a horse template")
        st.caption("Fills horse, owner, breeding farm, stallion, broodmare sire and trainer. Nothing is saved until you click Update Checklist.")
        st.button("Load into Checklist Editor", key=f"bd_editor_tpl_load_{owner_id}_{entry_id}",
                  disabled=st.session_state.get(choice_key) is None,
                  on_click=_bd_horse_template_load, args=(owner_id, entry_id, choice_key))


def _bd_editor_template_loaders(owner_id, entry):
    toggle = f"bd_editor_tpl_toggle_{owner_id}_{entry['id']}"
    if not st.checkbox("Use a horse template or race template", key=toggle,
                       help="Loads template values into this editor. Nothing is saved until you click Update Checklist."):
        return
    _bd_horse_template_loader(owner_id, entry)
    race_loader = globals().get("_rf_venue_editor_loader")
    if callable(race_loader):
        race_loader(owner_id, entry)
'''

import argparse
import ast
import re
import textwrap
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_review_filter_controls", "_bd_review_checklists", "_bd_exact_checkbox", "_bd_exact_value",
                 "_bd_exact_checked", "_bd_age_range", "_bd_age_state", "_bd_exact_key", "_bd_parse", "_bd_map", "_bd_connect"}
LABEL = re.compile(r"^(Second Filter )?(From|To) Weight Change \(kg\)$")


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def offset(self, lineno, column):
        line = self.lines[lineno - 1]
        return self.starts[lineno - 1] + len(line.encode("utf-8")[:column].decode("utf-8"))

    def start(self, node):
        return self.offset(node.lineno, node.col_offset)

    def end(self, node):
        return self.offset(node.end_lineno, node.end_col_offset)

    def line_start(self, node):
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        return self.starts[first - 1]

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

    def function_text(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 2


def top_functions(tree):
    return [n for n in tree.body if isinstance(n, ast.FunctionDef)]


def function_named(tree, name):
    found = [n for n in top_functions(tree) if n.name == name]
    if len(found) != 1:
        raise ValueError(f"Expected one {name}; found {len(found)}.")
    return found[0]


def parent_map(tree):
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


def body_list(parents, statement):
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def constants_in(call):
    values = [a.value for a in call.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    values += [k.value.value for k in call.keywords if isinstance(k.value, ast.Constant) and isinstance(k.value.value, str)]
    return values


def replace_function(source, tree, name, new_text):
    old = function_named(tree, name)
    nodes = ast.parse(new_text).body
    edit = (source.line_start(old), source.line_end(old), source.function_text(new_text))
    def action(o=old, n=nodes):
        index = tree.body.index(o)
        tree.body[index:index + 1] = n
    return edit, action


def plan_performance(source, tree):
    edits, actions = [], []
    for name, text in (("_bd_review_filter_controls", CONTROLS_NEW), ("_bd_review_checklists", REVIEW_NEW)):
        edit, action = replace_function(source, tree, name, text)
        edits.append(edit)
        actions.append(action)
    return edits, actions, [(PERF_FNS, ast.parse(PERF_FNS).body)]


def plan_reset(source, tree):
    edits, actions = [], []
    for name, scope in (("reset_filter_values", "first"), ("reset_second_filter_values", "second")):
        function = function_named(tree, name)
        if "owner_id" not in {a.arg for a in function.args.args}:
            raise ValueError(f"{name} does not take owner_id.")
        last = function.body[-1]
        text = f"_bd_reset_search_options(owner_id, '{scope}')"
        edits.append(source.insert_after(last, text))
        actions.append(lambda f=function, t=text: f.body.append(ast.parse(t).body[0]))
    return edits, actions


def plan_weight_change(source, tree, parents):
    edits, actions, notes, count = [], [], [], 0
    for function in top_functions(tree):
        if not any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(function)):
            continue
        found = {}
        for node in ast.walk(function):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call):
                for label in constants_in(node.value):
                    match = LABEL.match(label)
                    if match:
                        found.setdefault("second" if match.group(1) else "first", {}).setdefault(match.group(2), node)
        for scope, pair in sorted(found.items()):
            if set(pair) != {"From", "To"} or pair["From"].lineno >= pair["To"].lineno:
                continue
            first, last = pair["From"], pair["To"]
            name = f"{scope}_weight_change"
            from_name, to_name = first.targets[0].id, last.targets[0].id
            items = body_list(parents, first)
            index = items.index(first)
            enable = items[index - 1] if index else None
            newline = source.newline
            if (isinstance(enable, ast.Assign) and isinstance(enable.value, ast.Call)
                    and ast.unparse(enable.value.func) == "st.checkbox"):
                indent = source.indent(enable.lineno)
                original = "".join(source.lines[enable.lineno - 1:enable.end_lineno])
                original = "".join((indent + "        " + line[len(indent):]) if line.strip() else line for line in original.splitlines(True))
                text = (
                    f"{indent}with st.container(key='bd_side_{name}'):{newline}"
                    f"{indent}    _bd_side_by_side_css(){newline}"
                    f"{indent}    _bd_columns_{name} = st.columns(2){newline}"
                    f"{indent}    with _bd_columns_{name}[0]:{newline}"
                    f"{original.rstrip(chr(13) + chr(10))}{newline}"
                    f"{indent}    with _bd_columns_{name}[1]:{newline}"
                    f"{indent}        _bd_exact_checkbox(owner_id, '{name}'){newline}"
                )
                edits.append((source.starts[enable.lineno - 1], source.line_end(enable), text))
                snippet = ast.parse(textwrap.dedent(text.replace("\r\n", "\n"))).body[0]
                actions.append(lambda b=items, e=enable, s=snippet: b.__setitem__(b.index(e), s))
            else:
                edits.append(source.insert_before(first, f"_bd_exact_checkbox(owner_id, '{name}')"))
                actions.append(lambda b=items, f=first, n=name: b.insert(b.index(f), ast.parse(f"_bd_exact_checkbox(owner_id, '{n}')").body[0]))
            after = f"{to_name} = _bd_exact_value(owner_id, '{name}', {from_name}, {to_name})"
            edits.append(source.insert_after(last, after))
            actions.append(lambda l=last, t=after: (lambda b: b.insert(b.index(l) + 1, ast.parse(t).body[0]))(body_list(parents, l)))
            checked = f"_bd_exact_checked(owner_id, '{name}')"
            call = last.value
            existing = [k for k in call.keywords if k.arg == "disabled"]
            if existing:
                value = existing[0].value
                edits.append((source.start(value), source.end(value), f"({source.text[source.start(value):source.end(value)]}) or {checked}"))
                actions.append(lambda k=existing[0], c=checked: setattr(k, "value", ast.BoolOp(op=ast.Or(), values=[k.value, ast.parse(c, mode="eval").body])))
            else:
                tail = max([*call.args, *call.keywords], key=lambda n: (n.end_lineno, n.end_col_offset))
                edits.append((source.end(tail), source.end(tail), f", disabled={checked}"))
                actions.append(lambda c=call, t=checked: c.keywords.append(ast.keyword(arg="disabled", value=ast.parse(t, mode="eval").body)))
            count += 1
    if count == 0:
        notes.append("The Weight Change From/To filters were not recognized, so the From-as-To option was not added to them.")
    elif count < 2:
        notes.append("Only one of the two Weight Change filters was recognized for the From-as-To option.")
    return edits, actions, notes


def plan_editor(source, tree, parents):
    editor = function_named(tree, "render_checklist_editor")
    calls = [n for n in ast.walk(editor) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_rf_venue_editor_loader"]
    new = "_bd_editor_template_loaders(owner_id, entry)"
    if len(calls) == 1:
        statement = calls[0]
        edit = (source.start(statement), source.end(statement), new)
        return [edit], [lambda s=statement: setattr(s, "value", ast.parse(new).body[0].value)]
    forms = [n for n in ast.walk(editor) if isinstance(n, ast.With) and any(
        isinstance(i.context_expr, ast.Call) and ast.unparse(i.context_expr.func) == "st.form" for i in n.items)]
    if len(calls) == 0 and len(forms) == 1:
        form = forms[0]
        return ([source.insert_before(form, new)],
                [lambda f=form: (lambda b: b.insert(b.index(f), ast.parse(new).body[0]))(body_list(parents, f))])
    raise ValueError("The checklist editor was not recognized.")


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    names = {n.name for n in top_functions(tree)}
    if not PREREQUISITES <= names:
        raise ValueError("Run scripts/add-birthday.py, scripts/fix-birthday-and-search-criteria.py and scripts/fix-inputs20261212.py first.")
    main = function_named(tree, "main")
    edits, actions, notes, helper_blocks = [], [], [], []

    if "_bd_birthday_map_cached" not in names:
        more_edits, more_actions, blocks = plan_performance(source, tree)
        edits += more_edits
        actions += more_actions
        helper_blocks += blocks
        more_edits, more_actions = plan_reset(source, tree)
        edits += more_edits
        actions += more_actions
    already = any(isinstance(n, ast.Constant) and n.value == "first_weight_change" for n in ast.walk(tree))
    if not already:
        more_edits, more_actions, more_notes = plan_weight_change(source, tree, parents)
        edits += more_edits
        actions += more_actions
        notes += more_notes
    if "_bd_editor_template_loaders" not in names:
        try:
            more_edits, more_actions = plan_editor(source, tree, parents)
        except ValueError as error:
            notes.append(f"{error} The template loaders were not added to the checklist editor.")
        else:
            edits += more_edits
            actions += more_actions
            helper_blocks.append((EDITOR_FNS, ast.parse(EDITOR_FNS).body))
    if helper_blocks:
        edits.append((source.line_start(main), source.line_start(main), "".join(source.block(text) for text, _ in helper_blocks)))
        nodes = [node for _, body in helper_blocks for node in body]
        actions.append(lambda: tree.body.__setitem__(slice(tree.body.index(main), tree.body.index(main)), nodes))
    if not edits:
        return source_text, False, []
    for action in actions:
        action()
    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, text in reversed(ordered):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<make-changes-202612122200>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the requested updates.")
    return updated, True, notes


def main():
    parser = argparse.ArgumentParser(description="Clear From-as-To checks, add From-as-To for Weight Change, add template loaders to the checklist editor, and speed up the birthday search.")
    parser.add_argument("app_file", nargs="?", default="app.py")
    app = Path(parser.parse_args().app_file).resolve()
    if not app.is_file():
        raise SystemExit(f"Application file not found: {app}")
    original = app.read_bytes()
    try:
        updated, changed, notes = patch_source(original.decode("utf-8-sig"))
    except Exception as error:
        raise SystemExit(f"Validation failed. Application was not changed.\n{error}") from error
    if not changed:
        print("The 202612122200 changes are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-changes-202612122200-{stamp}.bak")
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
    for note in notes:
        print("Note: " + note)
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
