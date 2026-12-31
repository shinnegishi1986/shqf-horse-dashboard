#!/usr/bin/env python3
# scripts/adjust-odds-slide.py
# Requires scripts/sequence-ba-like-ui.py.
# The Odds range slider (first and second filter) now runs from 0 to 300 instead of 0 to 100. Dragging the right handle fully
# to the end still means "no limit"; the number boxes still accept values above 300.
# Run with Streamlit stopped: python scripts/adjust-odds-slide.py app.py   (a verified backup is made)

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

class Text:
    def __init__(self, source):
        self.source = source
        self.newline = "\r\n" if "\r\n" in source else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", source)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def span(self, node):
        return self.starts[node.lineno - 1], self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def segment(self, node):
        start, end = self.span(node)
        return self.source[start:end].replace("\r\n", "\n")

    def out(self, text):
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError(f"{label}: the expected code was not found exactly once. The app may differ from the expected version.")
    return text.replace(old, new, 1)


def before_line(text, needle, statements, label):
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        raise ValueError(f"{label}: the expected line was not found exactly once.")
    line = lines[hits[0]]
    indent = line[:len(line) - len(line.lstrip(" "))]
    lines[hits[0]:hits[0]] = [indent + statement for statement in statements]
    return "\n".join(lines)


OLD = '"odds": {"min": 0.0, "max": 100.0,'
NEW = '"odds": {"min": 0.0, "max": 300.0,'


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    if not any(isinstance(n, ast.FunctionDef) and n.name == "_rs_range_slider" for n in tree.body):
        raise ValueError("Run scripts/sequence-ba-like-ui.py first.")
    specs = next((n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_RS_SPECS" for t in n.targets)), None)
    if specs is None:
        raise ValueError("_RS_SPECS was not found. Run scripts/sequence-ba-like-ui.py first.")
    body = text.segment(specs)
    if NEW in body:
        return source_text, False
    body = replace_once(body, OLD, NEW, "_RS_SPECS")
    start, end = text.span(specs)
    updated = source_text[:start] + text.out(body) + source_text[end:]
    tree.body[tree.body.index(specs)] = ast.parse(body).body[0]
    compile(updated, "<adjust-odds-slide>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the odds slider range.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Set the odds range slider maximum to 300.")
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
        print("The odds slider maximum is already 300.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-odds-slider-300-{stamp}.bak")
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
