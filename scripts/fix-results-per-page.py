#!/usr/bin/env python3
# scripts/fix-results-per-page.py
#
# Fixes Checklist Review:
# TypeError: int() argument must be a string, a bytes-like object
# or a real number, not 'NoneType'
#
# Cause: the "Results per page" widget can retain an empty/invalid Session State
# value, and the existing no-competing-default helper then renders it empty.
# The patch repairs the stored value before the widget renders and guards the
# selected value afterwards. Existing valid choices are preserved.
#
# Does not change filters, records, database data, or global warnings.
# Creates a verified timestamped app.py backup.
#
# Stop Streamlit before running:
# python scripts/fix-results-per-page.py app.py

import argparse
import ast
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

VARIABLE = "_rpf_page_size_key"


def patch_source(source):
    tree = ast.parse(source)
    reviews = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "render_checklist_review_page"]
    if len(reviews) != 1:
        raise ValueError("Cannot uniquely identify render_checklist_review_page.")
    review = reviews[0]
    if any(isinstance(n, ast.Name) and n.id == VARIABLE for n in ast.walk(review)):
        return source, False
    matches = []
    for parent in ast.walk(review):
        for field in ("body", "orelse", "finalbody"):
            statements = getattr(parent, field, None)
            if not isinstance(statements, list):
                continue
            for statement in statements:
                if (isinstance(statement, ast.Assign) and len(statement.targets) == 1
                        and isinstance(statement.targets[0], ast.Name)
                        and statement.targets[0].id == "selected_page_size"
                        and isinstance(statement.value, ast.Call)):
                    matches.append((statements, statement))
    if len(matches) != 1:
        raise ValueError("Cannot uniquely identify the Results per page selection.")
    statements, statement = matches[0]
    call = statement.value
    if not (isinstance(call.func, ast.Name) and call.func.id == "_review_page_size_without_duplicate_default"):
        raise ValueError("Unexpected Results per page widget wrapper.")
    keys = [k.value for k in call.keywords if k.arg == "key"]
    if len(keys) != 1:
        raise ValueError("Cannot identify the Results per page widget key.")
    names = {n.id for n in ast.walk(review) if isinstance(n, ast.Name)}
    if not {"page_size_options", "saved_page_size", "saved_filter_key", "owner_id"} <= names:
        raise ValueError("The Results per page code does not have the expected variables.")
    before = ast.parse(
        f"{VARIABLE} = None\n"
        f"if {VARIABLE} in st.session_state and st.session_state[{VARIABLE}] not in page_size_options:\n"
        f"    st.session_state[{VARIABLE}] = saved_page_size\n"
    ).body
    before[0].value = keys[0]
    after = ast.parse(
        "if selected_page_size not in page_size_options:\n"
        "    selected_page_size = saved_page_size\n"
    ).body
    index = statements.index(statement)
    statements[index:index+1] = [*before, statement, *after]
    ast.fix_missing_locations(review)
    lines = source.splitlines(keepends=True)
    first = statement.lineno - 1
    indent = lines[first][:len(lines[first]) - len(lines[first].lstrip())]
    def block(nodes):
        text = "".join(ast.unparse(node) + "\n" for node in nodes)
        return "".join(indent + line if line.strip() else line for line in text.splitlines(keepends=True))
    lines[statement.end_lineno:statement.end_lineno] = [block(after)]
    lines[first:first] = [block(before)]
    updated = "".join(lines)
    compile(updated, "<results-per-page-fix>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the Results per page repair.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Repair empty Results per page selections in Checklist Review.")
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
        print("The Results per page repair is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-results-per-page-fix-{stamp}.bak")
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
    print("Results per page now repairs empty or invalid stored values before rendering.")
    print("The selected value is guarded before it is converted to an integer.")
    print("Restart Streamlit and reopen Checklist Review.")


if __name__ == "__main__":
    main()
