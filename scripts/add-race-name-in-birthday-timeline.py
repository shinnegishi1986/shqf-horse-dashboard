#!/usr/bin/env python3
# scripts/add-race-name-in-birthday-timeline.py
#
# Requires scripts/add-horse-birthday-timeline.py (the updated version with tap details).
# Horse birthday timeline popup: adds a "Race" line (race name) right after "Race date".
# The line is skipped for races without a race name.
#
# Stop Streamlit before running: python scripts/add-race-name-in-birthday-timeline.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

OLD_LINE = '                    ("Horse", horse), ("Race date", race_day.isoformat()),'
NEW_LINE = '                    ("Race", str(entry.get("race_name") or "").strip()),'


def patch_source(source_text):
    newline = "\r\n" if "\r\n" in source_text else "\n"
    lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", source_text)
    tree = ast.parse(source_text)
    node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_hb_render"), None)
    if node is None or "HORSE_BIRTHDAY_TIMELINE_V2" not in source_text:
        raise ValueError("Run the updated scripts/add-horse-birthday-timeline.py first.")
    segment = "".join(lines[node.lineno - 1:node.end_lineno])
    if NEW_LINE.strip() in segment:
        return source_text, False
    if segment.count(OLD_LINE) != 1:
        raise ValueError("The birthday timeline popup was not recognized.")
    start = sum(len(line) for line in lines[:node.lineno - 1])
    changed = segment.replace(OLD_LINE + newline, OLD_LINE + newline + NEW_LINE + newline, 1)
    if changed == segment:
        raise ValueError("The birthday timeline popup was not recognized.")
    updated = source_text[:start] + changed + source_text[start + len(segment):]
    expected = ast.parse(source_text)
    expected_node = next(n for n in expected.body if isinstance(n, ast.FunctionDef) and n.name == "_hb_render")
    replacement = ast.parse(changed).body[0]
    expected.body[expected.body.index(expected_node)] = replacement
    compile(updated, "<add-race-name-in-birthday-timeline>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(expected, include_attributes=False):
        raise ValueError("Unexpected changes outside the birthday timeline popup.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add the race name to the horse birthday timeline popup.")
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
        print("The race name is already installed in the birthday timeline.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-birthday-race-name-{stamp}.bak")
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
