#!/usr/bin/env python3
# scripts/fix-birthday.py
#
# Requires scripts/add-birthday.py.
#   - Adds a Birthday field to each horse in the Horses/Horse Templates editor and to the Add Horse form
#     (saved with Update / Add). Race Checklist already fills it from the horse when one is selected.
#   - Removes the "Horse Birthdays" sidebar page and the separate Horse birthdays section.
#   - Removes the Days Since Birthday column from the Checklist Review table (the From/To search remains).
#
# Stop Streamlit before running: python scripts/fix-birthday.py app.py
# Creates a verified timestamped app.py backup. Birthday data in the database is kept.
RUNTIME = r'''# HORSE_BIRTHDAY_TEMPLATE_V1
def _bd_success(result):
    return isinstance(result, (tuple, list)) and bool(result) and result[0] is True


def _bd_call_values(names, args, kwargs):
    values = dict(zip(names, args))
    values.update({key: value for key, value in kwargs.items() if key in names})
    return values


def _bd_template_birthday_field(template_type, owner_id, item_id):
    from datetime import date
    if template_type != "horse":
        return
    current = _bd_get(owner_id, item_id)
    key = f"bd_tpl_date_{owner_id}_{item_id}_{current.isoformat() if current else 'none'}"
    typed = st.date_input(
        "Birthday (optional)", value=current, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15 or choose it from the calendar. It is saved when you press Update.",
    )
    if typed is not None:
        st.caption("Days since birthday today: " + _bd_age_text((date.today() - typed).days))
    if current is not None:
        st.checkbox("Remove saved birthday when I press Update", key=key + "_remove")


def _bd_template_add_birthday_field(template_type, owner_id):
    from datetime import date
    if template_type != "horse":
        return
    st.date_input(
        "Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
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

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_review_checklists", "_bd_race_birthday_input", "_bd_add_checklist", "_bd_get", "_bd_set", "_bd_clear", "_bd_age_text"}
NEW_FUNCTIONS = {"_bd_success", "_bd_call_values", "_bd_template_birthday_field", "_bd_template_add_birthday_field",
                 "_bd_template_update", "_bd_template_add"}
OBSOLETE_FUNCTIONS = {"_bd_horse_birthday_section", "_bd_horse_birthday_page", "_bd_menu_options"}
COLUMN = "Days Since Birthday"


class Source:
    def __init__(self, text):
        self.text = text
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
        return line[len(line.rstrip("\r\n")):] or "\n"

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


def top_functions(tree):
    return [n for n in tree.body if isinstance(n, ast.FunctionDef)]


def parent_map(tree):
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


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
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            if len(value) == 1:
                raise ValueError("Removing a birthday statement would leave an empty block.")
            value[:] = [item for item in value if item is not statement]
            return
    raise ValueError("Cannot remove a statement.")


def statement_list(parents, statement):
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def calls_named(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


def is_expander(node):
    return isinstance(node, ast.With) and any(isinstance(i.context_expr, ast.Call) and ast.unparse(i.context_expr.func) == "st.expander" for i in node.items)


def find_template_function(tree):
    structured = []
    for function in top_functions(tree):
        loops = [n for n in ast.walk(function) if isinstance(n, ast.For) and isinstance(n.target, ast.Name)
                 and any(is_expander(w) for w in ast.walk(n))]
        if loops and calls_named(function, "update_template_item"):
            structured.append((function, loops))
    arguments = lambda f: {a.arg for a in [*f.args.posonlyargs, *f.args.args, *f.args.kwonlyargs]}
    specific = [(f, l) for f, l in structured if "template_type" not in arguments(f)
                and ("horse" in f.name.casefold() or any(isinstance(n, ast.Constant) and n.value == "horse" for n in ast.walk(f)))]
    generic = [(f, l) for f, l in structured if "template_type" in arguments(f)]
    for group in (specific, generic):
        if len(group) == 1:
            return group[0][0], group[0][1], "template_type" in arguments(group[0][0])
    raise ValueError("Cannot identify the horse template editor. Share the current Horses/Horse Templates page code so the birthday field can be attached there.")


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    names = {n.name for n in top_functions(tree)}
    if not PREREQUISITES <= names:
        raise ValueError("Run scripts/add-birthday.py first.")
    if (NEW_FUNCTIONS & names) and not NEW_FUNCTIONS <= names:
        raise ValueError("Conflicting or incomplete birthday template helpers already exist.")
    main = next((n for n in top_functions(tree) if n.name == "main"), None)
    if main is None:
        raise ValueError("Cannot find main().")
    edits, actions, notes = [], [], []

    for call in calls_named(main, "_bd_menu_options"):
        argument = call.args[0]
        edits += [(source.start(call), source.start(argument), ""), (source.end(argument), source.end(call), "")]
        actions.append(lambda c=call, a=argument: replace_node(parents, c, a))
    for node in ast.walk(main):
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and len(node.test.comparators) == 1
                and isinstance(node.test.comparators[0], ast.Constant) and node.test.comparators[0].value == "Horse Birthdays"):
            edits.append(source.delete_lines(node))
            actions.append(lambda n=node: remove_statement(parents, n))
    for node in ast.walk(main):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) \
                and node.value.func.id == "_bd_horse_birthday_section":
            edits.append(source.delete_lines(node))
            actions.append(lambda n=node: remove_statement(parents, n))
    for function in top_functions(tree):
        if function.name in OBSOLETE_FUNCTIONS:
            edits.append((source.line_start(function), source.line_end(function), ""))
            actions.append(lambda f=function: tree.body.remove(f))

    for dictionary in [n for n in ast.walk(tree) if isinstance(n, ast.Dict)]:
        for index, key in enumerate(dictionary.keys):
            if isinstance(key, ast.Constant) and key.value == COLUMN:
                previous = dictionary.values[index - 1]
                edits.append((source.end(previous), source.end(dictionary.values[index]), ""))
                actions.append(lambda d=dictionary, i=index: (d.keys.pop(i), d.values.pop(i)))
    for collection in [n for n in ast.walk(tree) if isinstance(n, ast.Set)]:
        for index, element in enumerate(collection.elts):
            if isinstance(element, ast.Constant) and element.value == COLUMN and index > 0:
                edits.append((source.end(collection.elts[index - 1]), source.end(element), ""))
                actions.append(lambda s=collection, e=element: s.elts.remove(e))

    if not NEW_FUNCTIONS <= names:
        function, loops, generic = find_template_function(tree)
        if not any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(function)):
            raise ValueError("The horse template editor does not expose owner_id.")
        expanders = [(loop, w) for loop in loops for w in ast.walk(loop) if is_expander(w)]
        if len(expanders) != 1:
            raise ValueError("Cannot uniquely identify the per-horse editor expander.")
        loop, expander = expanders[0]
        type_text = "template_type" if generic else "'horse'"
        field = f"_bd_template_birthday_field({type_text}, owner_id, {loop.target.id}['id'])"
        anchor = next((s for s in expander.body if isinstance(s, ast.Assign) and isinstance(s.value, ast.Call)
                       and ast.unparse(s.value.func) == "st.text_input"), None)
        field_node = ast.parse(field).body[0]
        if anchor is not None:
            edits.append(source.insert_after(anchor, field))
            actions.append(lambda a=anchor, b=expander.body, n=field_node: b.insert(b.index(a) + 1, n))
        else:
            edits.append(source.insert_before(expander.body[0], field))
            actions.append(lambda b=expander.body, n=field_node: b.insert(0, n))
        updates = calls_named(function, "update_template_item")
        if len(updates) != 1 or len(updates[0].args) < 3:
            raise ValueError("Cannot uniquely identify the horse template Update call.")
        adds = calls_named(function, "add_template_item")
        for call, wrapper, original in [(updates[0], "_bd_template_update", "update_template_item")] + [(a, "_bd_template_add", "add_template_item") for a in adds[:1]]:
            paren = source.text.index("(", source.end(call.func))
            if source.text[source.end(call.func):paren].strip():
                raise ValueError("Unexpected template call formatting.")
            edits += [(source.start(call.func), source.end(call.func), wrapper), (paren + 1, paren + 1, original + ", ")]
            actions.append(lambda c=call, w=wrapper, o=original: (setattr(c.func, "id", w), c.args.insert(0, ast.Name(id=o, ctx=ast.Load()))))
        if len(adds) == 1:
            forms = [w for w in ast.walk(function) if isinstance(w, ast.With) and any(
                isinstance(i.context_expr, ast.Call) and ast.unparse(i.context_expr.func) == "st.form" for i in w.items)
                and any(c is adds[0] for c in ast.walk(w))]
            submit = None
            if forms:
                form = min(forms, key=lambda w: sum(1 for _ in ast.walk(w)))
                submit = next((s for s in form.body if any(isinstance(c, ast.Call) and ast.unparse(c.func) == "st.form_submit_button" for c in ast.walk(s))), None)
            if submit is not None:
                add_field = f"_bd_template_add_birthday_field({type_text}, owner_id)"
                edits.append(source.insert_before(submit, add_field))
                actions.append(lambda s=submit, b=form.body, n=ast.parse(add_field).body[0]: b.insert(b.index(s), n))
            else:
                notes.append("The Add Horse form was not recognized, so a birthday can be entered after the horse is added.")
        else:
            notes.append("The Add Horse form was not recognized, so a birthday can be entered after the horse is added.")
        helpers = ast.parse(RUNTIME).body
        edits.append((source.line_start(main), source.line_start(main), RUNTIME.strip().replace("\n", "\r\n" if "\r\n" in source_text else "\n") + ("\r\n" if "\r\n" in source_text else "\n") * 3))
        actions.append(lambda: tree.body.__setitem__(slice(tree.body.index(main), tree.body.index(main)), helpers))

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
    compile(updated, "<fix-birthday>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the birthday template update.")
    return updated, True, notes


def main():
    parser = argparse.ArgumentParser(description="Move horse birthdays into the horse template and remove the menu page and review table column.")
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
        print("The horse birthday template fix is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-fix-birthday-{stamp}.bak")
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
    print("Horse birthday is now part of the horse template. The menu page and review table column were removed.")
    print("Race Checklist still fills the birthday from the horse template. Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
