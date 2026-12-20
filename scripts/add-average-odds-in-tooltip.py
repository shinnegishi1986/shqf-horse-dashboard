#!/usr/bin/env python3
# scripts/add-average-odds-in-tooltip.py
#
# Requires scripts/tooltip-for-matrix.py and scripts/fix-tooltip-calc.py.
# Matrix cell popups (bracket/horse number and jockey/venue): adds "Avg odds" (all finished races in the cell) and
# "Avg odds (top 3)" (only the 1st-3rd finishes), so you can see whether the condition was met by popular
# (low odds) or unpopular (high odds) horses. Races without odds are skipped; "N/A" if none have odds.
#
# Stop Streamlit before running: python scripts/add-average-odds-in-tooltip.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
PAIRS_NEW = r'''def _mxp_pairs(title, entries):
    from datetime import date
    finished = [e for e in entries if str(e.get("finished_place") or "").strip().isdecimal()]
    runs = len(finished)
    wins = sum(1 for e in finished if str(e.get("finished_place")).strip() == "1")
    hits = sum(1 for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3"))

    def average(key, scale=None):
        values = [v for v in (_mxp_number(e, key) for e in finished) if v is not None]
        return sum(values) / len(values) if values else None

    def money(value):
        text = f"{value:,.1f}"
        return text[:-2] if text.endswith(".0") else text

    prize, distance, interval = average("prize"), average("distance"), average("interval_days")

    def mean_odds(items):
        values = [v for v in (_mxp_number(e, "odds") for e in items) if v is not None]
        return sum(values) / len(values) if values else None

    odds_all = mean_odds(finished)
    odds_top = mean_odds([e for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3")])
    today = date.today()
    top_dates = [d for d in (_ct_date(e.get("date_of_race")) for e in finished
                             if str(e.get("finished_place")).strip() in ("1", "2", "3")) if d is not None]
    latest = max(top_dates, default=None)
    return [
        ("Cell", title),
        ("Races", f"{runs} finished"),
        ("Win rate", f"{wins / runs:.0%} ({wins}/{runs})" if runs else "N/A"),
        ("Top 3", f"{hits / runs:.0%} ({hits}/{runs})" if runs else "N/A"),
        ("Avg odds", f"{odds_all:,.1f}" if odds_all is not None else "N/A"),
        ("Avg odds (top 3)", f"{odds_top:,.1f}" if odds_top is not None else "N/A"),
        ("Avg prize", money(prize) if prize is not None else "N/A"),
        ("Avg distance", f"{distance:,.0f} m" if distance is not None else "N/A"),
        ("Avg days since last race", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Days since latest top 3", f"{(today - latest).days} days ago ({latest.isoformat()})" if latest else "No top 3 yet"),
    ]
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
        return self.starts[node.lineno - 1]

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def text_of(self, text, gap):
        return text.strip().replace("\n", self.newline) + self.newline * gap


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "_mxp_pairs" not in functions:
        raise ValueError("Run scripts/tooltip-for-matrix.py first.")
    old = functions["_mxp_pairs"]
    segment = ast.get_source_segment(source_text, old)
    if "Avg odds" in segment:
        return source_text, False
    if "Days since latest top 3" not in segment:
        raise ValueError("Run scripts/fix-tooltip-calc.py first.")
    start, end = source.line_start(old), source.line_end(old)
    updated = source_text[:start] + source.text_of(PAIRS_NEW, 0) + source_text[end:]
    tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(PAIRS_NEW).body
    compile(updated, "<add-average-odds-in-tooltip>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the popup calculation.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add average odds to the matrix cell popups.")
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
        print("Average odds are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-average-odds-{stamp}.bak")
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
