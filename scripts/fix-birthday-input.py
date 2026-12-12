#!/usr/bin/env python3
# scripts/fix-birthday-input.py
#
# Requires scripts/add-birthday-in-horse-templates.py.
# Fixes the Horse Templates birthday not showing/saving until it is typed a second time:
#  - the pending birthday is now applied again after the page finishes, in the same run, and the page refreshes;
#  - it stays pending for a few runs until the horse exists, instead of being dropped after one run.
#
# Stop Streamlit before running: python scripts/fix-birthday-input.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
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
    flushes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_bd_template_flush"]
    if len(flushes) != 1 or not any(isinstance(n, ast.FunctionDef) and n.name == "_bd_template_streamlit" for n in tree.body):
        raise ValueError("Run scripts/add-birthday-in-horse-templates.py first.")
    already = any(isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name)
                  and s.value.func.id == "_bd_template_flush" and s.value.keywords for s in tree.body)
    if already:
        return source_text, False
    old = flushes[0]
    final = final_main_call(tree)
    new_nodes = ast.parse(FLUSH_NEW).body
    after = "_bd_template_flush(rerun=True)"
    edits = [
        (source.line_start(old), source.line_end(old), FLUSH_NEW.strip().replace("\n", source.newline) + source.newline),
    ]
    insert_at = source.line_end(final)
    prefix = "" if source.lines[final.end_lineno - 1].endswith(("\n", "\r")) else source.newline
    edits.append((insert_at, insert_at, prefix + after + source.newline))
    tree.body[tree.body.index(old):tree.body.index(old) + 1] = new_nodes
    tree.body.insert(tree.body.index(final) + 1, ast.parse(after).body[0])
    updated = source_text
    for start, end, text in sorted(edits, reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<fix-birthday-input>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the birthday save fix.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Make the Horse Templates birthday save immediately and reliably.")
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
