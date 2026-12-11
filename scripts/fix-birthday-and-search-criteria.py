#!/usr/bin/env python3
# scripts/fix-birthday-and-search-criteria.py
#
# Requires scripts/add-birthday.py (scripts/fix-birthday.py is not required).
#   - Race Checklist: Horse Birthday moves below Previous Race Date.
#   - Horse templates: Horse Birthday field per horse and in the Add form (saved with Update/Add, or its own
#     Save birthday button when the Update call is not recognized).
#   - Checklist Review: "From/To days since birthday" search (example 567 to 765) with a From-as-To option.
#   - Checklist Review filters: "Use From value as To value" for Horse Weight, Bracket Number and Horse Number
#     in the first and second filter.
#   - Removes the Horse Birthdays menu page/section and the Days Since Birthday table column.
#
# Stop Streamlit before running: python scripts/fix-birthday-and-search-criteria.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
TEMPLATE_HELPERS = r'''# HORSE_BIRTHDAY_TEMPLATE_V2
def _bd_success(result):
    return isinstance(result, (tuple, list)) and bool(result) and result[0] is True


def _bd_call_values(names, args, kwargs):
    values = dict(zip(names, args))
    values.update({key: value for key, value in kwargs.items() if key in names})
    return values


def _bd_template_save_callback(owner_id, item_id, key):
    flash = f"bd_tpl_msg_{owner_id}_{item_id}"
    try:
        if st.session_state.get(key + "_remove"):
            _bd_clear(owner_id, item_id)
            st.session_state[flash] = "Birthday removed."
        elif st.session_state.get(key) is None:
            st.session_state[flash] = "Choose a birthday first."
        else:
            _bd_set(owner_id, item_id, st.session_state[key])
            st.session_state[flash] = "Birthday saved."
    except Exception as error:
        st.session_state[flash] = f"Birthday not saved: {error}"


def _bd_template_birthday_field(template_type, owner_id, item_id, with_button=False):
    from datetime import date
    if template_type != "horse":
        return
    current = _bd_get(owner_id, item_id)
    key = f"bd_tpl_date_{owner_id}_{item_id}_{current.isoformat() if current else 'none'}"
    message = st.session_state.pop(f"bd_tpl_msg_{owner_id}_{item_id}", None)
    if message:
        st.info(message)
    typed = st.date_input(
        "Horse Birthday (optional)", value=current, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15 or choose it from the calendar."
        + ("" if with_button else " It is saved when you press Update."),
    )
    if typed is not None:
        st.caption("Days since birthday today: " + _bd_age_text((date.today() - typed).days))
    if current is not None:
        st.checkbox("Remove saved birthday" + ("" if with_button else " when I press Update"), key=key + "_remove")
    if with_button:
        st.button("Save birthday", key=key + "_save", on_click=_bd_template_save_callback,
                  args=(owner_id, item_id, key))


def _bd_template_add_birthday_field(template_type, owner_id):
    from datetime import date
    if template_type != "horse":
        return
    st.date_input(
        "Horse Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=f"bd_tpl_add_date_{owner_id}", format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15. It is saved with the new horse.",
    )


def _bd_template_update(function, *args, **kwargs):
    result = function(*args, **kwargs)
    values = _bd_call_values(("template_type", "item_id", "owner_id", "new_value"), args, kwargs)
    if values.get("template_type") != "horse" or not _bd_success(result):
        return result
    owner_id, item_id = values.get("owner_id"), values.get("item_id")
    if owner_id is None or item_id is None:
        return result
    try:
        current = _bd_get(owner_id, item_id)
        key = f"bd_tpl_date_{owner_id}_{item_id}_{current.isoformat() if current else 'none'}"
        if st.session_state.get(key + "_remove"):
            _bd_clear(owner_id, item_id)
        else:
            typed = st.session_state.get(key)
            if typed is not None and typed != current:
                _bd_set(owner_id, item_id, typed)
    except Exception as error:
        st.warning(f"The horse was updated, but the birthday could not be saved: {error}")
    return result


def _bd_template_add(function, *args, **kwargs):
    result = function(*args, **kwargs)
    values = _bd_call_values(("template_type", "owner_id", "value"), args, kwargs)
    if values.get("template_type") != "horse" or not _bd_success(result):
        return result
    owner_id = values.get("owner_id")
    typed = st.session_state.get(f"bd_tpl_add_date_{owner_id}")
    if owner_id is None or typed is None:
        return result
    try:
        horse_id = find_template_item_id("horse", owner_id, values.get("value"))
        if horse_id is not None:
            _bd_set(owner_id, horse_id, typed)
    except Exception as error:
        st.warning(f"The horse was added, but the birthday could not be saved: {error}")
    return result
'''
EXACT_HELPERS = r'''# SEARCH_FROM_AS_TO_V1
def _bd_exact_key(owner_id, name):
    return f"bd_exact_{owner_id}_{name}"


def _bd_exact_checked(owner_id, name):
    return bool(st.session_state.get(_bd_exact_key(owner_id, name), False))


def _bd_exact_checkbox(owner_id, name):
    return st.checkbox(
        "Use From value as To value", key=_bd_exact_key(owner_id, name),
        help="Searches for exactly the From value. The To field is ignored while this is checked.",
    )


def _bd_exact_value(owner_id, name, from_value, to_value):
    if _bd_exact_checked(owner_id, name) and from_value is not None:
        return from_value
    return to_value
'''
REVIEW_FN = r'''def _bd_review_checklists(owner_id, checklists):
    birthdays = _bd_map(owner_id)
    enriched = []
    for entry in checklists:
        item = dict(entry)
        born = birthdays.get(item.get("horse_id"))
        item["horse_birthday"] = born.isoformat() if born else ""
        item["horse_age_days"] = _bd_days(born, item.get("date_of_race"))
        enriched.append(item)
    stored_from = f"bd_age_stored_from_{owner_id}"
    stored_to = f"bd_age_stored_to_{owner_id}"
    widget_from = f"bd_age_widget_from_{owner_id}"
    widget_to = f"bd_age_widget_to_{owner_id}"
    for stored, widget in ((stored_from, widget_from), (stored_to, widget_to)):
        if widget not in st.session_state and st.session_state.get(stored) is not None:
            st.session_state[widget] = st.session_state[stored]
    with st.expander("🎂 Days since horse birthday (on race day)", expanded=True):
        exact = _bd_exact_checkbox(owner_id, "birthday_days")
        left, right = st.columns(2)
        with left:
            minimum = st.number_input("From days since birthday", min_value=0, max_value=36500, value=None, step=1,
                                      placeholder="Example: 567", key=widget_from)
        with right:
            maximum = st.number_input("To days since birthday", min_value=0, max_value=36500, value=None, step=1,
                                      placeholder="Example: 765", key=widget_to, disabled=exact)
        st.session_state[stored_from] = minimum
        st.session_state[stored_to] = maximum
        if exact and minimum is not None:
            maximum = minimum
        if minimum is None and maximum is None:
            known = sum(1 for item in enriched if item["horse_age_days"] is not None)
            st.caption(f"{known} of {len(enriched)} checklists have a birthday-based age. "
                       "Leave both fields empty to show all checklists. Rows without a birthday are excluded while a range is set.")
            return enriched
        if minimum is not None and maximum is not None and minimum > maximum:
            st.warning("From is greater than To, so no checklist can match.")
            return []
        matched = [
            item for item in enriched
            if item["horse_age_days"] is not None
            and (minimum is None or item["horse_age_days"] >= minimum)
            and (maximum is None or item["horse_age_days"] <= maximum)
        ]
        unknown = sum(1 for item in enriched if item["horse_age_days"] is None)
        st.caption(f"{len(matched)} of {len(enriched)} checklists match. {unknown} without a usable birthday are excluded. "
                   "This range applies to the first and second filter.")
        return matched
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_review_checklists", "_bd_race_birthday_input", "_bd_add_checklist", "_bd_get", "_bd_set", "_bd_clear", "_bd_age_text"}
OBSOLETE_FUNCTIONS = {"_bd_horse_birthday_section", "_bd_horse_birthday_page", "_bd_menu_options"}
COLUMN = "Days Since Birthday"
LABEL = re.compile(r"^(Second Filter )?(From|To) (Bracket Number|Horse Number|Horse Weight \(kg\))")
FIELD_NAMES = {"Bracket Number": "bracket", "Horse Number": "horse", "Horse Weight (kg)": "weight"}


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

    def delete_lines(self, node):
        return (self.line_start(node), self.line_end(node), "")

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
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def replace_node(parents, old, new):
    parent = parents[old]
    for field, value in ast.iter_fields(parent):
        if value is old:
            setattr(parent, field, new)
            return
        if isinstance(value, list) and any(item is old for item in value):
            value[[i for i, item in enumerate(value) if item is old][0]] = new
            return
    raise ValueError("Cannot update the source tree.")


def remove_statement(parents, statement):
    items = body_list(parents, statement)
    if len(items) == 1:
        raise ValueError("Removing a birthday statement would leave an empty block.")
    items[:] = [item for item in items if item is not statement]


def calls_named(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


def assigned(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]


def is_expander(node):
    return isinstance(node, ast.With) and any(isinstance(i.context_expr, ast.Call) and ast.unparse(i.context_expr.func) == "st.expander" for i in node.items)


def function_arguments(function):
    return {a.arg for a in [*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs]}


def find_template_function(tree):
    def loops_of(function):
        return [n for n in ast.walk(function) if isinstance(n, ast.For) and isinstance(n.target, ast.Name)
                and any(is_expander(w) for w in ast.walk(n))]
    with_update = [(f, loops_of(f)) for f in top_functions(tree) if loops_of(f) and calls_named(f, "update_template_item")]
    specific = [(f, l) for f, l in with_update if "template_type" not in function_arguments(f)
                and ("horse" in f.name.casefold() or any(isinstance(n, ast.Constant) and n.value == "horse" for n in ast.walk(f)))]
    generic = [(f, l) for f, l in with_update if "template_type" in function_arguments(f)]
    for group in (specific, generic):
        if len(group) == 1:
            return group[0][0], group[0][1], "template_type" in function_arguments(group[0][0])
    named = [(f, loops_of(f)) for f in top_functions(tree) if loops_of(f) and "horse" in f.name.casefold() and "template" in f.name.casefold()]
    if len(named) == 1:
        return named[0][0], named[0][1], "template_type" in function_arguments(named[0][0])
    raise ValueError("The horse template editor was not recognized.")


def wrap_call_edits(source, call, wrapper, original):
    paren = source.text.index("(", source.end(call.func))
    if source.text[source.end(call.func):paren].strip():
        raise ValueError("Unexpected call formatting.")
    edits = [(source.start(call.func), source.end(call.func), wrapper), (paren + 1, paren + 1, original + ", ")]
    action = lambda c=call, w=wrapper, o=original: (setattr(c.func, "id", w), c.args.insert(0, ast.Name(id=o, ctx=ast.Load())))
    return edits, action


def plan_template(source, tree, main):
    function, loops, generic = find_template_function(tree)
    if not any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(function)):
        raise ValueError("The horse template editor does not expose owner_id.")
    expanders = [(loop, w) for loop in loops for w in ast.walk(loop) if is_expander(w)]
    if len(expanders) != 1:
        raise ValueError("The per-horse expander was not unique.")
    loop, expander = expanders[0]
    type_text = "template_type" if generic else "'horse'"
    updates = calls_named(function, "update_template_item")
    use_update = len(updates) == 1 and len(updates[0].args) >= 3
    suffix = "" if use_update else ", True"
    field = f"_bd_template_birthday_field({type_text}, owner_id, {loop.target.id}['id']{suffix})"
    edits, actions, notes = [], [], []
    anchor = next((s for s in expander.body if isinstance(s, ast.Assign) and isinstance(s.value, ast.Call)
                   and ast.unparse(s.value.func) == "st.text_input"), None)
    node = ast.parse(field).body[0]
    if anchor is not None:
        edits.append(source.insert_after(anchor, field))
        actions.append(lambda a=anchor, b=expander.body, n=node: b.insert(b.index(a) + 1, n))
    else:
        edits.append(source.insert_before(expander.body[0], field))
        actions.append(lambda b=expander.body, n=node: b.insert(0, n))
    if use_update:
        more, action = wrap_call_edits(source, updates[0], "_bd_template_update", "update_template_item")
        edits += more
        actions.append(action)
    else:
        notes.append("The horse editor's Update call was not recognized, so the birthday field has its own Save birthday button.")
    adds = calls_named(function, "add_template_item")
    placed = False
    if len(adds) == 1:
        forms = [w for w in ast.walk(function) if isinstance(w, ast.With) and any(
            isinstance(i.context_expr, ast.Call) and ast.unparse(i.context_expr.func) == "st.form" for i in w.items)
            and any(c is adds[0] for c in ast.walk(w))]
        if forms:
            form = min(forms, key=lambda w: sum(1 for _ in ast.walk(w)))
            submit = next((s for s in form.body if any(isinstance(c, ast.Call) and ast.unparse(c.func) == "st.form_submit_button" for c in ast.walk(s))), None)
            if submit is not None:
                add_field = f"_bd_template_add_birthday_field({type_text}, owner_id)"
                edits.append(source.insert_before(submit, add_field))
                actions.append(lambda s=submit, b=form.body, n=ast.parse(add_field).body[0]: b.insert(b.index(s), n))
                more, action = wrap_call_edits(source, adds[0], "_bd_template_add", "add_template_item")
                edits += more
                actions.append(action)
                placed = True
    if not placed:
        notes.append("The Add Horse form was not recognized, so a birthday can be entered after the horse is added.")
    return edits, actions, notes


def plan_race_move(source, tree, parents):
    race = function_named(tree, "render_race_checklist_page")
    moves = [n for n in ast.walk(race) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_bd_race_birthday_input"]
    previous = assigned(race, "previous_race_date")
    if len(moves) != 1 or len(previous) != 1:
        raise ValueError("Cannot place the Race Checklist horse birthday below Previous Race Date.")
    statement, anchor = moves[0], previous[0]
    items, target = body_list(parents, statement), body_list(parents, anchor)
    if items is target and items.index(statement) == items.index(anchor) + 1:
        return [], []
    text = ast.unparse(statement)
    edits = [source.delete_lines(statement), source.insert_after(anchor, text)]
    def action(s=statement, a=anchor):
        remove_statement(parents, s)
        target.insert(target.index(a) + 1, s)
    return edits, [action]


def plan_exact(source, tree, parents):
    edits, actions, notes, count = [], [], [], 0
    for function in top_functions(tree):
        found = {}
        for node in ast.walk(function):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call):
                for arg in node.value.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and LABEL.match(arg.value):
                        match = LABEL.match(arg.value)
                        scope = "second" if match.group(1) else "first"
                        found.setdefault((scope, FIELD_NAMES[match.group(3)]), {}).setdefault(match.group(2), node)
        if not any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(function)):
            continue
        for (scope, field), pair in sorted(found.items()):
            if set(pair) != {"From", "To"} or pair["From"].lineno >= pair["To"].lineno:
                continue
            first, last = pair["From"], pair["To"]
            name = f"{scope}_{field}"
            from_name, to_name = first.targets[0].id, last.targets[0].id
            call = last.value
            edits.append(source.insert_before(first, f"_bd_exact_checkbox(owner_id, '{name}')"))
            actions.append(lambda f=first, n=name: (lambda b: b.insert(b.index(f), ast.parse(f"_bd_exact_checkbox(owner_id, '{n}')").body[0]))(body_list(parents, f)))
            after = f"{to_name} = _bd_exact_value(owner_id, '{name}', {from_name}, {to_name})"
            edits.append(source.insert_after(last, after))
            actions.append(lambda l=last, t=after: (lambda b: b.insert(b.index(l) + 1, ast.parse(t).body[0]))(body_list(parents, l)))
            checked = f"_bd_exact_checked(owner_id, '{name}')"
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
        notes.append("The Horse Weight, Bracket Number and Horse Number From/To filters were not recognized, so the From-as-To option was not added.")
    elif count < 6:
        notes.append(f"The From-as-To option was added to {count} of 6 Horse Weight, Bracket Number and Horse Number filters; the others were not recognized.")
    return edits, actions, notes


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    names = {n.name for n in top_functions(tree)}
    if not PREREQUISITES <= names:
        raise ValueError("Run scripts/add-birthday.py first.")
    main = function_named(tree, "main")
    edits, actions, notes, helpers = [], [], [], []

    for call in calls_named(main, "_bd_menu_options"):
        argument = call.args[0]
        edits += [(source.start(call), source.start(argument), ""), (source.end(argument), source.end(call), "")]
        actions.append(lambda c=call, a=argument: replace_node(parents, c, a))
    for node in ast.walk(main):
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and len(node.test.comparators) == 1
                and isinstance(node.test.comparators[0], ast.Constant) and node.test.comparators[0].value == "Horse Birthdays") or (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                and node.value.func.id == "_bd_horse_birthday_section"):
            edits.append(source.delete_lines(node))
            actions.append(lambda n=node: remove_statement(parents, n))
    for function in top_functions(tree):
        if function.name in OBSOLETE_FUNCTIONS:
            edits.append((source.line_start(function), source.line_end(function), ""))
            actions.append(lambda f=function: tree.body.remove(f))
    for dictionary in [n for n in ast.walk(tree) if isinstance(n, ast.Dict)]:
        for index, key in enumerate(dictionary.keys):
            if isinstance(key, ast.Constant) and key.value == COLUMN:
                edits.append((source.end(dictionary.values[index - 1]), source.end(dictionary.values[index]), ""))
                actions.append(lambda d=dictionary, i=index: (d.keys.pop(i), d.values.pop(i)))
    for collection in [n for n in ast.walk(tree) if isinstance(n, ast.Set)]:
        for index, element in enumerate(collection.elts):
            if isinstance(element, ast.Constant) and element.value == COLUMN and index > 0:
                edits.append((source.end(collection.elts[index - 1]), source.end(element), ""))
                actions.append(lambda s=collection, e=element: s.elts.remove(e))

    if "_bd_template_birthday_field" not in names:
        try:
            more_edits, more_actions, more_notes = plan_template(source, tree, main)
        except ValueError as error:
            notes.append(f"{error} Horse templates were not changed. Share the current Horses/Horse Templates page code to attach the birthday field there.")
        else:
            edits += more_edits
            actions += more_actions
            notes += more_notes
            helpers.append((template_block := TEMPLATE_HELPERS, ast.parse(TEMPLATE_HELPERS).body))

    more_edits, more_actions = plan_race_move(source, tree, parents)
    edits += more_edits
    actions += more_actions

    if "_bd_exact_checkbox" not in names:
        old = function_named(tree, "_bd_review_checklists")
        edits.append((source.line_start(old), source.line_end(old), REVIEW_FN.strip().replace("\n", source.newline) + source.newline * 2))
        actions.append(lambda o=old: tree.body.__setitem__(tree.body.index(o), ast.parse(REVIEW_FN).body[0]))
        more_edits, more_actions, more_notes = plan_exact(source, tree, parents)
        edits += more_edits
        actions += more_actions
        notes += more_notes
        helpers.append((EXACT_HELPERS, ast.parse(EXACT_HELPERS).body))

    if helpers:
        edits.append((source.line_start(main), source.line_start(main), "".join(source.block(text) for text, _ in helpers)))
        nodes = [node for _, body in helpers for node in body]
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
    compile(updated, "<fix-birthday-and-search-criteria>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the requested updates.")
    return updated, True, notes


def main():
    parser = argparse.ArgumentParser(description="Place horse birthday below Previous Race Date, add From/To days since birthday search, and add From-as-To filter options.")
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
        print("These birthday and search changes are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-birthday-search-criteria-{stamp}.bak")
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
    print("Updated Race Checklist, Checklist Review search, and the horse template birthday field where recognized.")
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
