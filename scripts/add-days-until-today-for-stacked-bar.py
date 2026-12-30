#!/usr/bin/env python3
# scripts/add-days-until-today-for-stacked-bar.py
# Requires scripts/add-tooltip-information-for-stacked-bar.py.
# Venue, Jockey, Trainer and Stallion Dominance tooltips: adds four lines -- Last matched date and Days until today
# (latest race date among all records of that category), and Last matched date (top 3) and Days until today (top 3)
# (latest race date among that category's 1st-3rd place finishes). "N/A" when no dated record exists.
# Run with Streamlit stopped: python scripts/add-days-until-today-for-stacked-bar.py app.py   (a verified backup is made)
NEW_STATS = r'''def _dom_stats(entries):
    from datetime import date

    def mean(items, key):
        values = [e.get(key) for e in items if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]
        return sum(values) / len(values) if values else None

    finished = [e for e in entries if str(e.get("finished_place") or "").strip().isdecimal()]
    wins = [e for e in finished if str(e.get("finished_place")).strip() == "1"]
    top3 = [e for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3")]
    prize, distance, interval = mean(entries, "prize"), mean(top3, "distance"), mean(top3, "interval_days")
    today = date.today()

    def latest(items):
        days = [d for d in (parse_race_date(e.get("date_of_race")) for e in items) if d is not None]
        return max(days, default=None)

    def when(day):
        return (day.isoformat(), f"{(today - day).days:,} days") if day else ("N/A", "N/A")

    last_all, last_top = when(latest(entries)), when(latest(top3))

    def rate(items):
        return f"{len(items) / len(finished):.1%} ({len(items)}/{len(finished)})" if finished else "N/A"

    return [
        ["Avg prize (all records)", f"¥{prize:,.0f}" if prize is not None else "N/A"],
        ["Top-3 rate", rate(top3)],
        ["Win rate", rate(wins)],
        ["Avg distance (top 3)", f"{distance:,.0f} m" if distance is not None else "N/A"],
        ["Avg days since last race (top 3)", f"{interval:,.0f} days" if interval is not None else "N/A"],
        ["Last matched date", last_all[0]],
        ["Days until today", last_all[1]],
        ["Last matched date (top 3)", last_top[0]],
        ["Days until today (top 3)", last_top[1]],
    ]
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("_dom_stats", "parse_race_date")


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


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    missing = [name for name in REQUIRED if name not in functions]
    if missing:
        raise ValueError("Run scripts/add-tooltip-information-for-stacked-bar.py first (missing: " + ", ".join(missing) + ").")
    old = functions["_dom_stats"]
    if "Last matched date" in text.segment(old):
        return source_text, False
    start, end = text.span(old)
    updated = source_text[:start] + text.out(NEW_STATS.strip()) + source_text[end:]
    tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(NEW_STATS).body
    compile(updated, "<add-days-until-today-for-stacked-bar>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the dominance tooltip statistics.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add last matched dates to the Dominance chart tooltips.")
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
        print("The last matched dates are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-days-until-today-{stamp}.bak")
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
