#!/usr/bin/env python3
# scripts/fix-inputs20261212.py
#
# Requires scripts/add-birthday.py and scripts/fix-birthday-and-search-criteria.py.
#   - Horse Templates page: "Horse birthday" field under Horse, saved with Save template and used by Race Checklist.
#   - Checklist Review: Days Since Birthday From/To (and From-as-To) now sit inside Search and Filter Checklists.
#   - Checklist Review: "Enable ... filter" and "Use From value as To value" checkboxes are side by side.
#
# Stop Streamlit before running: python scripts/fix-inputs20261212.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
SIDE_CSS = r'''# BIRTHDAY_REVIEW_PANEL_V1
def _bd_side_by_side_css():
    st.markdown(
        "<style>[class*='st-key-bd_side_'] [data-testid='stHorizontalBlock']{flex-wrap:nowrap !important;gap:.75rem;}"
        "[class*='st-key-bd_side_'] [data-testid='stColumn']{min-width:0 !important;}</style>",
        unsafe_allow_html=True,
    )


'''
REVIEW_PANEL = r'''def _bd_age_state(owner_id):
    return {
        "from": (f"bd_age_widget_from_{owner_id}", f"bd_age_stored_from_{owner_id}"),
        "to": (f"bd_age_widget_to_{owner_id}", f"bd_age_stored_to_{owner_id}"),
        "exact": (f"bd_exact_{owner_id}_birthday_days", f"bd_age_stored_exact_{owner_id}"),
    }


def _bd_age_range(owner_id):
    values = {}
    for name, (widget, stored) in _bd_age_state(owner_id).items():
        values[name] = st.session_state[widget] if widget in st.session_state else st.session_state.get(stored)
    minimum, maximum, exact = values["from"], values["to"], bool(values["exact"])
    if exact and minimum is not None:
        maximum = minimum
    return minimum, maximum


def _bd_review_filter_controls(owner_id):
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
    if summary is None:
        return
    matched, total, unknown, active = summary
    if active:
        st.caption(f"{matched} of {total} checklists match. {unknown} without a usable birthday are excluded. "
                   "This range applies to the first and second filter.")
    else:
        st.caption(f"{total - unknown} of {total} checklists have a birthday-based age. "
                   "Leave both fields empty to show all checklists.")


def _bd_review_checklists(owner_id, checklists, show_controls=True):
    birthdays = _bd_map(owner_id)
    enriched = []
    for entry in checklists:
        item = dict(entry)
        born = birthdays.get(item.get("horse_id"))
        item["horse_birthday"] = born.isoformat() if born else ""
        item["horse_age_days"] = _bd_days(born, item.get("date_of_race"))
        enriched.append(item)
    if show_controls:
        with st.expander("🎂 Days since horse birthday (on race day)", expanded=True):
            _bd_review_filter_controls(owner_id)
    minimum, maximum = _bd_age_range(owner_id)
    unknown = sum(1 for item in enriched if item["horse_age_days"] is None)
    if minimum is None and maximum is None:
        st.session_state[f"bd_age_summary_{owner_id}"] = (len(enriched), len(enriched), unknown, False)
        return enriched
    if minimum is not None and maximum is not None and minimum > maximum:
        st.warning("Days since birthday: From is greater than To, so no checklist can match.")
        st.session_state[f"bd_age_summary_{owner_id}"] = (0, len(enriched), unknown, True)
        return []
    matched = [
        item for item in enriched
        if item["horse_age_days"] is not None
        and (minimum is None or item["horse_age_days"] >= minimum)
        and (maximum is None or item["horse_age_days"] <= maximum)
    ]
    st.session_state[f"bd_age_summary_{owner_id}"] = (len(matched), len(enriched), unknown, True)
    return matched
'''
FORM_HELPERS = r'''# HORSE_BIRTHDAY_TEMPLATE_FORM_V1
def _bd_template_form_birthday(owner_id, horse_name):
    from datetime import date
    name = " ".join(str(horse_name or "").split())
    horse_id = find_template_item_id("horse", owner_id, name) if name else None
    current = _bd_get(owner_id, horse_id) if horse_id is not None else None
    token = current.isoformat() if current else "none"
    key = f"bd_ht_date_{owner_id}_{name.casefold() or 'new'}_{token}"
    typed = st.date_input(
        "Horse birthday", value=current, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15. It is saved with the horse when you save the template "
        "and fills the Race Checklist when this horse is selected.",
    )
    remove = False
    if typed is not None:
        st.caption("Days since birthday today: " + _bd_age_text((date.today() - typed).days))
    if current is not None:
        remove = st.checkbox("Remove saved birthday", key=key + "_remove")
    return None if remove else typed, remove


def _bd_template_queue(owner_id, horse_name, form_value):
    birthday, remove = form_value if isinstance(form_value, tuple) else (form_value, False)
    name = " ".join(str(horse_name or "").split())
    if name and (birthday is not None or remove):
        st.session_state["_bd_ht_pending"] = {"owner": owner_id, "name": name, "birthday": birthday, "remove": remove}


def _bd_template_flush():
    pending = st.session_state.pop("_bd_ht_pending", None)
    if not pending:
        return
    try:
        horse_id = find_template_item_id("horse", pending["owner"], pending["name"])
        if horse_id is None:
            return
        if pending["remove"]:
            _bd_clear(pending["owner"], horse_id)
        elif pending["birthday"] is not None:
            _bd_set(pending["owner"], horse_id, pending["birthday"])
    except Exception as error:
        st.warning(f"The horse template was saved, but the birthday could not be saved: {error}")
'''

import argparse
import ast
import re
import textwrap
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_exact_checkbox", "_bd_review_checklists", "_bd_race_birthday_input", "_bd_get", "_bd_set", "_bd_clear", "_bd_age_text"}
EXACT_NAME = re.compile(r"^(first|second)_(bracket|horse|weight)$")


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

    def insert_at_body_start(self, statement, text):
        return self.insert_before(statement, text)

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3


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
        value = getattr(parents[statement], field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def calls_named(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


def constants_in(call):
    values = [a.value for a in call.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    values += [k.value.value for k in call.keywords if isinstance(k.value, ast.Constant) and isinstance(k.value.value, str)]
    return values


def first_statement_index(function):
    body = function.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        return 1
    return 0


def plan_review_panel(source, tree, parents):
    review = function_named(tree, "render_checklist_review_page")
    calls = calls_named(review, "_bd_review_checklists")
    anchors = [n for n in ast.walk(review) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
               and "To Days Since Last Race" in constants_in(n.value)]
    old = function_named(tree, "_bd_review_checklists")
    new_nodes = ast.parse(REVIEW_PANEL).body
    edits = [(source.line_start(old), source.line_end(old), REVIEW_PANEL.strip().replace("\n", source.newline) + source.newline * 2)]
    actions = [lambda o=old: tree.body.__setitem__(slice(tree.body.index(o), tree.body.index(o) + 1), new_nodes)]
    notes = []
    if len(calls) == 1 and len(anchors) == 1 and len(calls[0].args) == 2 and not calls[0].keywords \
            and any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(review)):
        call, anchor = calls[0], anchors[0]
        edits.append((source.end(call.args[-1]), source.end(call.args[-1]), ", show_controls=False"))
        actions.append(lambda c=call: c.keywords.append(ast.keyword(arg="show_controls", value=ast.Constant(value=False))))
        statement = "_bd_review_filter_controls(owner_id)"
        edits.append(source.insert_after(anchor, statement))
        actions.append(lambda a=anchor: (lambda b: b.insert(b.index(a) + 1, ast.parse(statement).body[0]))(body_list(parents, a)))
    else:
        notes.append("The Search and Filter Checklists panel was not recognized, so the days-since-birthday search stays in its own box at the top.")
    return edits, actions, notes, new_nodes


def plan_side_by_side(source, tree, parents):
    edits, actions = [], []
    for statement in [n for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                      and isinstance(n.value.func, ast.Name) and n.value.func.id == "_bd_exact_checkbox"]:
        call = statement.value
        if len(call.args) != 2 or not isinstance(call.args[1], ast.Constant) or not EXACT_NAME.match(str(call.args[1].value)):
            continue
        name = call.args[1].value
        items = body_list(parents, statement)
        index = items.index(statement)
        if index == 0:
            continue
        enable = items[index - 1]
        if not (isinstance(enable, ast.Assign) and isinstance(enable.value, ast.Call) and ast.unparse(enable.value.func) == "st.checkbox"):
            continue
        indent = source.indent(enable.lineno)
        original = "".join(source.lines[enable.lineno - 1:enable.end_lineno])
        original = "".join((indent + "        " + line[len(indent):]) if line.strip() else line for line in original.splitlines(True))
        newline = source.newline
        text = (
            f"{indent}with st.container(key='bd_side_{name}'):{newline}"
            f"{indent}    _bd_side_by_side_css(){newline}"
            f"{indent}    _bd_columns_{name} = st.columns(2){newline}"
            f"{indent}    with _bd_columns_{name}[0]:{newline}"
            f"{original.rstrip(chr(13) + chr(10))}{newline}"
            f"{indent}    with _bd_columns_{name}[1]:{newline}"
            f"{indent}        _bd_exact_checkbox(owner_id, '{name}'){newline}"
        )
        edits.append((source.starts[enable.lineno - 1], source.line_end(statement), text))
        snippet = ast.parse(textwrap.dedent(text.replace("\r\n", "\n"))).body[0]
        def action(items=items, enable=enable, statement=statement, snippet=snippet):
            position = items.index(enable)
            items[position:position + 2] = [snippet]
        actions.append(action)
    return edits, actions


def plan_horse_template_form(source, tree, parents):
    candidates = []
    for function in top_functions(tree):
        if function.name == "main":
            continue
        values = {n.value for n in ast.walk(function) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        if any(re.fullmatch(r"save template", v.strip(), re.I) for v in values) and "Horse" in values:
            candidates.append(function)
    if len(candidates) != 1:
        raise ValueError("The Horse Templates page was not recognized.")
    function = candidates[0]
    horse_assigns = [n for n in ast.walk(function) if isinstance(n, ast.Assign) and len(n.targets) == 1
                     and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call) and "Horse" in constants_in(n.value)]
    saves = [n for n in ast.walk(function) if isinstance(n, ast.Call) and ast.unparse(n.func) in {"st.button", "st.form_submit_button"}
             and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)
             and re.fullmatch(r"save template", n.args[0].value.strip(), re.I)]
    if len(horse_assigns) != 1 or len(saves) != 1:
        raise ValueError("The Horse field or Save template button was not unique.")
    horse, save = horse_assigns[0], saves[0]
    child_parents = parent_map(function)
    node, branch = save, None
    while node in child_parents:
        parent = child_parents[node]
        if isinstance(parent, ast.If) and node is parent.test or (isinstance(parent, ast.If) and any(n is save for n in ast.walk(parent.test))):
            branch = parent
            break
        if isinstance(parent, ast.Assign):
            variable = parent.targets[0].id if isinstance(parent.targets[0], ast.Name) else None
            later = [n for n in ast.walk(function) if isinstance(n, ast.If) and isinstance(n.test, ast.Name) and n.test.id == variable and n.lineno > parent.lineno]
            if variable and later:
                branch = min(later, key=lambda n: n.lineno)
            break
        node = parent
    if branch is None:
        raise ValueError("The Save template action was not recognized.")
    owner = "owner_id" if any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(function)) else "st.session_state.user_id"
    horse_name = horse.targets[0].id
    first = function.body[first_statement_index(function)]
    prefix = "_bd_form_birthday = (None, False)\n_bd_template_flush()"
    field = f"_bd_form_birthday = _bd_template_form_birthday({owner}, {horse_name})"
    queue = f"_bd_template_queue({owner}, {horse_name}, _bd_form_birthday)"
    edits = [source.insert_before(first, prefix), source.insert_after(horse, field), source.insert_before(branch.body[0], queue)]
    actions = [
        lambda: function.body.__setitem__(slice(first_statement_index(function), first_statement_index(function)), ast.parse(prefix).body),
        lambda: (lambda b: b.insert(b.index(horse) + 1, ast.parse(field).body[0]))(body_list(parents, horse)),
        lambda: branch.body.insert(0, ast.parse(queue).body[0]),
    ]
    return edits, actions


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    names = {n.name for n in top_functions(tree)}
    if not PREREQUISITES <= names:
        raise ValueError("Run scripts/add-birthday.py and scripts/fix-birthday-and-search-criteria.py first.")
    main = function_named(tree, "main")
    edits, actions, notes, helper_blocks = [], [], [], []

    if "_bd_review_filter_controls" not in names:
        more_edits, more_actions, more_notes, _ = plan_review_panel(source, tree, parents)
        edits += more_edits
        actions += more_actions
        notes += more_notes
        extra = ast.parse(SIDE_CSS).body
        helper_blocks.append((SIDE_CSS, extra))
    more_edits, more_actions = plan_side_by_side(source, tree, parents)
    edits += more_edits
    actions += more_actions

    if "_bd_template_form_birthday" not in names:
        try:
            more_edits, more_actions = plan_horse_template_form(source, tree, parents)
        except ValueError as error:
            notes.append(f"{error} The Horse Templates form was not changed. Share the Horse Templates page code to attach the birthday field there.")
        else:
            edits += more_edits
            actions += more_actions
            helper_blocks.append((FORM_HELPERS, ast.parse(FORM_HELPERS).body))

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
    compile(updated, "<fix-inputs20261212>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the requested updates.")
    return updated, True, notes


def main():
    parser = argparse.ArgumentParser(description="Move the days-since-birthday search into the filter panel, add the Horse Templates birthday field, and place enable/From-as-To checkboxes side by side.")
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
        print("The 20261212 input changes are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-fix-inputs20261212-{stamp}.bak")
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
