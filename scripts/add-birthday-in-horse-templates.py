#!/usr/bin/env python3
# scripts/add-birthday-in-horse-templates.py
#
# Requires scripts/add-birthday.py.
# Adds a "Horse birthday" date field directly under the Horse field on the Horse Templates page.
# It is saved with Save template (applied on the next page refresh) and fills Race Checklist for that horse.
# Works without editing the Horse Templates page code: it hooks the page's Horse field and Save template button.
#
# Stop Streamlit before running: python scripts/add-birthday-in-horse-templates.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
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
PROXY = r'''# HORSE_TEMPLATE_BIRTHDAY_PROXY_V1
import functools as _bd_functools


def _bd_template_page_active(real):
    page = real.session_state.get("app_navigation_page")
    if page is None:
        return True
    text = str(page).casefold()
    return "horse" in text and "template" in text


def _bd_widget_label(args, kwargs):
    label = args[0] if args else kwargs.get("label")
    return " ".join(label.split()).casefold() if isinstance(label, str) else ""


class _BdTemplateStreamlit:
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
                    object.__setattr__(proxy, "_bd_form", _bd_template_form_birthday(owner_id, result))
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


def _bd_template_streamlit(real):
    return real if isinstance(real, _BdTemplateStreamlit) else _BdTemplateStreamlit(real)
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_get", "_bd_set", "_bd_clear", "_bd_age_text"}
FORM_FUNCTIONS = {"_bd_template_form_birthday", "_bd_template_queue", "_bd_template_flush"}
PROXY_FUNCTIONS = {"_bd_template_streamlit", "_bd_template_page_active", "_bd_widget_label"}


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

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3


def module_main_call(tree):
    found = []
    for statement in tree.body:
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) \
                and isinstance(statement.value.func, ast.Name) and statement.value.func.id == "main":
            found.append(statement)
        elif isinstance(statement, ast.If) and isinstance(statement.test, ast.Compare) \
                and isinstance(statement.test.left, ast.Name) and statement.test.left.id == "__name__" \
                and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "main" for n in ast.walk(statement)):
            found.append(statement)
    if len(found) != 1 or found[0] is not tree.body[-1]:
        raise ValueError("Cannot find the final main() call at the end of the application.")
    return found[0]


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    if not PREREQUISITES <= names:
        raise ValueError("Run scripts/add-birthday.py first.")
    if names & PROXY_FUNCTIONS:
        if not PROXY_FUNCTIONS <= names:
            raise ValueError("Conflicting or incomplete horse template birthday helpers already exist.")
        return source_text, False
    mains = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
    if len(mains) != 1:
        raise ValueError("Cannot find main().")
    main = mains[0]
    final_call = module_main_call(tree)
    present = FORM_FUNCTIONS & names
    if present and present != FORM_FUNCTIONS:
        raise ValueError("Incomplete horse template birthday form helpers already exist.")
    blocks = []
    if not present:
        blocks.append(FORM_HELPERS)
    blocks.append(PROXY)
    helper_nodes = [node for block in blocks for node in ast.parse(block).body]
    activation = "st = _bd_template_streamlit(st)\n_bd_template_flush()"
    tree.body[tree.body.index(main):tree.body.index(main)] = helper_nodes
    tree.body[tree.body.index(final_call):tree.body.index(final_call)] = ast.parse(activation).body
    edits = [
        (source.line_start(main), source.line_start(main), "".join(source.block(block) for block in blocks)),
        (source.line_start(final_call), source.line_start(final_call), activation.replace("\n", source.newline) + source.newline),
    ]
    updated = source_text
    for start, end, text in sorted(edits, reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<add-birthday-in-horse-templates>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the horse template birthday update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add a Horse birthday field under Horse on the Horse Templates page.")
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
        print("The Horse Templates birthday field is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-horse-template-birthday-{stamp}.bak")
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
    print("The Horse Templates page now shows a Horse birthday field under Horse.")
    print("It is saved with Save template and fills the Race Checklist when the horse is selected.")
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
