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
FORM_NEW = r'''def _bd_template_form_birthday(owner_id, horse_name, key_base=None):
    from datetime import date
    name = " ".join(str(horse_name or "").split())
    key = f"{key_base}_birthday" if key_base else f"bd_ht_date_{owner_id}"
    horse_id = find_template_item_id("horse", owner_id, name) if name else None
    current = _bd_get(owner_id, horse_id) if horse_id is not None else None
    if key not in st.session_state:
        st.session_state[key] = current
    typed = st.date_input(
        "Horse birthday", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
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
'''
CLASS_NEW = r'''class _BdTemplateStreamlit:
    def __init__(self, real):
        object.__setattr__(self, "_bd_real", real)
        object.__setattr__(self, "_bd_horse", None)
        object.__setattr__(self, "_bd_form", (None, False))

    def __getattr__(self, name):
        value = getattr(self._bd_real, name)
        if name == "selectbox" and callable(value) and _bd_template_page_active(self._bd_real):
            return self._bd_wrap_horse_field(value)
        if name in ("button", "form_submit_button") and callable(value) and _bd_template_page_active(self._bd_real):
            return self._bd_wrap_save_button(value)
        return value

    def __setattr__(self, name, value):
        setattr(self._bd_real, name, value)

    def __dir__(self):
        return dir(self._bd_real)

    def _bd_wrap_horse_field(self, function):
        proxy = self

        @_bd_functools.wraps(function)
        def wrapper(*args, **kwargs):
            result = function(*args, **kwargs)
            if _bd_widget_label(args, kwargs) == "horse":
                owner_id = proxy._bd_real.session_state.get("user_id")
                object.__setattr__(proxy, "_bd_horse", result)
                if owner_id is not None:
                    object.__setattr__(proxy, "_bd_form", _bd_template_form_birthday(owner_id, result, kwargs.get("key")))
            return result

        return wrapper

    def _bd_wrap_save_button(self, function):
        proxy = self

        @_bd_functools.wraps(function)
        def wrapper(*args, **kwargs):
            result = function(*args, **kwargs)
            if result and _bd_widget_label(args, kwargs) == "save template":
                owner_id = proxy._bd_real.session_state.get("user_id")
                if owner_id is not None:
                    _bd_template_queue(owner_id, proxy._bd_horse, proxy._bd_form)
            return result

        return wrapper
'''
FLUSH_NEW = r'''def _bd_template_flush(rerun=False):
    pending = st.session_state.get("_bd_ht_pending")
    if not pending:
        return
    applied = False
    try:
        horse_id = find_template_item_id("horse", pending["owner"], pending["name"])
        if horse_id is None:
            pending["age"] = pending.get("age", 0) + 1
            if pending["age"] >= 4:
                st.session_state.pop("_bd_ht_pending", None)
            return
        st.session_state.pop("_bd_ht_pending", None)
        if pending["remove"]:
            _bd_clear(pending["owner"], horse_id)
            applied = True
        elif pending["birthday"] is not None:
            _bd_set(pending["owner"], horse_id, pending["birthday"])
            applied = True
    except Exception as error:
        st.session_state.pop("_bd_ht_pending", None)
        st.warning(f"The horse template was saved, but the birthday could not be saved: {error}")
        return
    if applied and rerun:
        st.rerun()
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
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        return self.starts[first - 1]

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def text_of(self, text):
        return text.strip().replace("\n", self.newline) + self.newline


def only(tree, kind, name):
    found = [n for n in tree.body if isinstance(n, kind) and n.name == name]
    if len(found) != 1:
        raise ValueError("Run scripts/add-birthday-in-horse-templates.py first.")
    return found[0]


def final_main_call(tree):
    found = []
    for statement in tree.body:
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) \
                and isinstance(statement.value.func, ast.Name) and statement.value.func.id == "main":
            found.append(statement)
        elif isinstance(statement, ast.If) and isinstance(statement.test, ast.Compare) \
                and isinstance(statement.test.left, ast.Name) and statement.test.left.id == "__name__" \
                and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "main" for n in ast.walk(statement)):
            found.append(statement)
    if len(found) != 1:
        raise ValueError("Cannot find the final main() call.")
    return found[0]


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    form = only(tree, ast.FunctionDef, "_bd_template_form_birthday")
    proxy = only(tree, ast.ClassDef, "_BdTemplateStreamlit")
    flush = only(tree, ast.FunctionDef, "_bd_template_flush")
    edits = []
    if "key_base" not in {a.arg for a in form.args.args}:
        edits.append((source.line_start(form), source.line_end(form), source.text_of(FORM_NEW) + source.newline))
        tree.body[tree.body.index(form):tree.body.index(form) + 1] = ast.parse(FORM_NEW).body
        edits.append((source.line_start(proxy), source.line_end(proxy), source.text_of(CLASS_NEW) + source.newline))
        tree.body[tree.body.index(proxy):tree.body.index(proxy) + 1] = ast.parse(CLASS_NEW).body
    if "rerun" not in {a.arg for a in flush.args.args}:
        edits.append((source.line_start(flush), source.line_end(flush), source.text_of(FLUSH_NEW) + source.newline))
        tree.body[tree.body.index(flush):tree.body.index(flush) + 1] = ast.parse(FLUSH_NEW).body
        final = final_main_call(tree)
        after = "_bd_template_flush(rerun=True)"
        position = source.line_end(final)
        prefix = "" if source.lines[final.end_lineno - 1].endswith(("\n", "\r")) else source.newline
        edits.append((position, position, prefix + after + source.newline))
        tree.body.insert(tree.body.index(final) + 1, ast.parse(after).body[0])
    if not edits:
        return source_text, False
    updated = source_text
    for start, end, text in sorted(edits, reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<fix-birthday-input>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the birthday save fix.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Fix the Horse Templates birthday being empty after Save template.")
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
        print("The birthday save fix is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-fix-birthday-input-{stamp}.bak")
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
