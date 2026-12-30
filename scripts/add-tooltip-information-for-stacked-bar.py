#!/usr/bin/env python3
# scripts/add-tooltip-information-for-stacked-bar.py
# Checklist Review > Venue, Jockey, Trainer and Stallion Dominance: each segment/legend tooltip now also shows
#   Avg prize (all records), Top-3 rate, Win rate, Avg distance (top 3), Avg days since last race (top 3).
# Rates are finishing-place based (records without a finished place are not counted); the combined "Other" segment
# gets the same statistics for all the categories it contains.
# Run with Streamlit stopped: python scripts/add-tooltip-information-for-stacked-bar.py app.py   (a verified backup is made)
DOM_BLOCK = r'''# DOMINANCE_TOOLTIP_STATS_V1
def _dom_stats(entries):
    def mean(items, key):
        values = [e.get(key) for e in items if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]
        return sum(values) / len(values) if values else None

    finished = [e for e in entries if str(e.get("finished_place") or "").strip().isdecimal()]
    wins = [e for e in finished if str(e.get("finished_place")).strip() == "1"]
    top3 = [e for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3")]
    prize, distance, interval = mean(entries, "prize"), mean(top3, "distance"), mean(top3, "interval_days")

    def rate(items):
        return f"{len(items) / len(finished):.1%} ({len(items)}/{len(finished)})" if finished else "N/A"

    return [
        ["Avg prize (all records)", f"¥{prize:,.0f}" if prize is not None else "N/A"],
        ["Top-3 rate", rate(top3)],
        ["Win rate", rate(wins)],
        ["Avg distance (top 3)", f"{distance:,.0f} m" if distance is not None else "N/A"],
        ["Avg days since last race (top 3)", f"{interval:,.0f} days" if interval is not None else "N/A"],
    ]
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("render_review_stacked_count_charts", "_review_count_chart_rows", "_render_review_stacked_count_chart")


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
        raise ValueError("This app.py is missing: " + ", ".join(missing) + ".")
    if "_dom_stats" in functions:
        return source_text, False
    edits = []

    def rewrite(name, steps):
        node = functions[name]
        body = text.segment(node)
        for old, new in steps:
            body = replace_once(body, old, new, name)
        start, end = text.span(node)
        edits.append((start, end, text.out(body)))
        parsed = ast.parse(body).body[0]
        parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed

    rewrite("_review_count_chart_rows", [
        ("def _review_count_chart_rows(counts, labels, total, top_limit=20):",
         "def _review_count_chart_rows(counts, labels, total, top_limit=20, members=None):"),
        ('                "order": order,\n',
         '                "order": order,\n                "stats": _dom_stats(members.get(category_key, [])) if members is not None else [],\n'),
        ("    remainder = total - shown_count\n",
         "    remainder = total - shown_count\n    shown_keys = {key for key, _ in ranked}\n"
         "    leftover = [e for k, items in (members or {}).items() if k not in shown_keys for e in items]\n"),
        ('                "order": len(rows),\n',
         '                "order": len(rows),\n                "stats": _dom_stats(leftover) if members is not None else [],\n'),
    ])
    rewrite("_render_review_stacked_count_chart", [
        ("'share': count / total, 'color':", "'share': count / total, 'stats': row.get('stats') or [], 'color':"),
        ('<div id="tooltip-share"></div>',
         '<div id="tooltip-share"></div><div id="tooltip-stats" style="margin-top:4px;font-size:12px"></div>'),
        ('"Share: " + percentFormat.format(row.share);',
         '"Share: " + percentFormat.format(row.share);\\n    const statsBox = document.getElementById("tooltip-stats");\\n'
         '    statsBox.textContent = "";\\n    (row.stats || []).forEach(function(pair) {\\n'
         '        const line = document.createElement("div");\\n        line.textContent = pair[0] + ": " + pair[1];\\n'
         '        statsBox.appendChild(line);\\n    });'),
        ("height=355", "height=420"),
    ])
    rewrite("render_review_stacked_count_charts", [
        ("    stallion_labels = {}\n",
         "    stallion_labels = {}\n    venue_members = {}\n    jockey_members = {}\n    trainer_members = {}\n    stallion_members = {}\n"),
        ("        venue_counts[venue_key] += 1\n", "        venue_counts[venue_key] += 1\n        venue_members.setdefault(venue_key, []).append(entry)\n"),
        ("        jockey_counts[jockey_key] += 1\n", "        jockey_counts[jockey_key] += 1\n        jockey_members.setdefault(jockey_key, []).append(entry)\n"),
        ("        trainer_counts[trainer_key] += 1\n", "        trainer_counts[trainer_key] += 1\n        trainer_members.setdefault(trainer_key, []).append(entry)\n"),
        ("        stallion_counts[stallion_key] += 1\n", "        stallion_counts[stallion_key] += 1\n        stallion_members.setdefault(stallion_key, []).append(entry)\n"),
        ("_review_count_chart_rows(venue_counts, venue_labels, total)", "_review_count_chart_rows(venue_counts, venue_labels, total, members=venue_members)"),
        ("_review_count_chart_rows(jockey_counts, jockey_labels, total)", "_review_count_chart_rows(jockey_counts, jockey_labels, total, members=jockey_members)"),
        ("_review_count_chart_rows(trainer_counts, trainer_labels, total)", "_review_count_chart_rows(trainer_counts, trainer_labels, total, members=trainer_members)"),
        ("_review_count_chart_rows(stallion_counts, stallion_labels, total)", "_review_count_chart_rows(stallion_counts, stallion_labels, total, members=stallion_members)"),
    ])
    rows_fn = functions["_review_count_chart_rows"]
    edits.append((text.starts[rows_fn.lineno - 1], text.starts[rows_fn.lineno - 1], text.out(DOM_BLOCK.strip() + "\n\n\n")))
    current = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_review_count_chart_rows")
    tree.body[tree.body.index(current):tree.body.index(current)] = ast.parse(DOM_BLOCK).body

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<add-tooltip-information-for-stacked-bar>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the dominance chart update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add statistics to the Dominance chart tooltips.")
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
        print("The dominance tooltip statistics are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-dominance-tooltip-{stamp}.bak")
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
