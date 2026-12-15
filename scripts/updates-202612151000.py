#!/usr/bin/env python3
# scripts/updates-202612151000.py
#
# Requires scripts/condition-timeline.py (and the earlier Checklist Review scripts).
#   1. Checklist Review: the "Filtered Checklists" results table is now optional ("Show filtered results table",
#      off by default). Pagination, editing, CSV download, metrics and charts still work.
#   2. Checklist Review: optional "Show condition timeline by venue" checkbox directly below
#      "Show condition timeline by distance" (rows are venues, dots are races that met the current conditions).
#
# Stop Streamlit before running: python scripts/updates-202612151000.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
VENUE_TL = r'''# CONDITION_TIMELINE_VENUE_V1
def _ct_render_venue(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show condition timeline by venue", value=False, key=f"review_condition_timeline_venue_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the venue timeline", value=False,
                                 key=f"review_condition_timeline_venue_second_{owner_id}")
    records = second if use_second and second is not None else first
    points = []
    for entry in records:
        day = _ct_date(entry.get("date_of_race"))
        if day is None:
            continue
        place = str(entry.get("finished_place") or "").strip()
        venue = str(entry.get("venue_name") or "").strip() or "No venue selected"
        points.append((day, venue, int(place) if place.isdecimal() else None, entry))
    scope = "Second filter" if use_second else "First filter"
    if not points:
        st.info("No dated records match the current conditions.")
        return
    points.sort(key=lambda item: item[0])
    cap = 3000
    trimmed = max(0, len(points) - cap)
    points = points[-cap:]
    counts = {}
    for _, venue, _, _ in points:
        counts[venue] = counts.get(venue, 0) + 1
    venues = sorted(counts, key=lambda name: (-counts[name], name.casefold()))[:25]
    hidden = len(counts) - len(venues)
    shown = set(venues)
    points = [p for p in points if p[1] in shown]
    left, right, top, bottom, band = 120, 150, 16, 34, 44
    width, height = 940, top + bottom + band * len(venues)
    plot = width - left - right
    first_day, last_day = points[0][0], points[-1][0]
    span = max((last_day - first_day).days, 1)
    x_of = lambda day: left + plot * ((day - first_day).days / span)
    rows = {venue: index for index, venue in enumerate(venues)}
    groups = {}
    for day, venue, place, entry in points:
        groups.setdefault((venue, day), []).append((place, entry))
    summary = {venue: [0, 0] for venue in venues}
    for (venue, day), items in groups.items():
        for place, _ in items:
            if place is not None:
                summary[venue][0] += 1
                summary[venue][1] += 1 if place <= 3 else 0
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="Timeline of races by venue">']
    for venue, index in rows.items():
        y = top + band * index + band / 2
        finished, hits = summary[venue]
        rate = f"{hits}/{finished} top 3 ({hits / finished:.0%})" if finished else "no finished places"
        name = venue if len(venue) <= 16 else venue[:15] + "…"
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="#334155" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#f8fafc" font-size="12"><title>{escape(venue)}</title>{escape(name)}</text>')
        parts.append(f'<text x="{width - right + 10}" y="{y + 4:.1f}" fill="#cbd5e1" font-size="11">{escape(rate)}</text>')
    for step in range(6):
        day = first_day.fromordinal(first_day.toordinal() + round(span * step / 5))
        x = x_of(day)
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{height - bottom + 6}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 10}" text-anchor="middle" fill="#cbd5e1" font-size="11">{day.strftime("%Y-%m-%d")}</text>')
    for (venue, day), items in sorted(groups.items(), key=lambda item: item[0][1]):
        count = len(items)
        for index, (place, entry) in enumerate(sorted(items, key=lambda item: (item[0] is None, item[0] or 0))):
            y = top + band * rows[venue] + band / 2 + (index - (count - 1) / 2) * min(8, (band - 12) / max(count, 1))
            colour = "#34d399" if place is not None and place <= 3 else ("#94a3b8" if place is not None else "none")
            stroke = "#f8fafc" if place is None else "#0f172a"
            label = f"{day.isoformat()} | {venue} | " + (f"finished {place}" if place is not None else "no finished place")
            horse = str(entry.get("horse_name") or "").strip()
            if horse:
                label += f" | {horse}"
            parts.append(f'<circle cx="{x_of(day):.1f}" cy="{y:.1f}" r="5" fill="{colour}" stroke="{stroke}" stroke-width="1.2"><title>{escape(label)}</title></circle>')
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish (condition paid off)</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower (condition met, no top 3)</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span></div>')
    html = ('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;padding:8px;background:#111827;'
            'color:#f8fafc;font-family:-apple-system,Segoe UI,sans-serif">'
            f'<div style="font-weight:700;margin-bottom:4px">Condition timeline by venue</div>{legend}{"".join(parts)}</body></html>')
    notes = []
    if trimmed:
        notes.append(f"The oldest {trimmed} record(s) are not drawn.")
    if hidden:
        notes.append(f"{hidden} venue(s) with the fewest races are hidden (25 rows maximum).")
    st.caption(f"{scope}: each dot is a race that met the current conditions, placed by race date and venue. Rows on the right show how often "
               f"races at that venue finished in the top three, so you can decide whether a venue matters or can be ignored. " + " ".join(notes))
    components.html(html, height=int(height + 90), scrolling=False)
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import textwrap


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def insert_after(self, statement, text):
        eol = self.eol(statement.end_lineno)
        prefix = "" if self.lines[statement.end_lineno - 1].endswith(("\n", "\r")) else eol
        position = self.line_end(statement)
        return (position, position, prefix + self.indent(statement.lineno) + text + eol)

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3


def siblings_of(parents, statement):
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "_ct_render" not in functions or "render_checklist_review_page" not in functions or "main" not in functions:
        raise ValueError("Run scripts/condition-timeline.py first.")
    review = functions["render_checklist_review_page"]
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    edits, actions = [], []
    helper_nodes = []

    if "_ct_render_venue" not in functions:
        calls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                 and isinstance(n.value.func, ast.Name) and n.value.func.id == "_ct_render"]
        if len(calls) != 1:
            raise ValueError("The distance timeline call in Checklist Review was not recognized.")
        anchor = calls[0]
        text = "_ct_render_venue(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
        edits.append(source.insert_after(anchor, text))
        actions.append(lambda: (lambda b: b.insert(b.index(anchor) + 1, ast.parse(text).body[0]))(siblings_of(parents, anchor)))
        helper_nodes = ast.parse(VENUE_TL).body

    already = any(isinstance(n, ast.Constant) and n.value == "Show filtered results table" for n in ast.walk(review))
    if not already:
        frames = [n for n in ast.walk(review) if isinstance(n, ast.Assign) and len(n.targets) == 1
                  and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "summary_df"]
        if len(frames) != 1:
            raise ValueError("The filtered results table was not recognized.")
        frame = frames[0]
        items = siblings_of(parents, frame)
        position = items.index(frame)
        shown = items[position + 1] if position + 1 < len(items) else None
        if not (isinstance(shown, ast.Expr) and "summary_df" in ast.unparse(shown)):
            raise ValueError("The filtered results table display was not recognized.")
        later = [n for n in ast.walk(review) if isinstance(n, ast.Name) and n.id == "summary_df" and n.lineno > shown.end_lineno]
        if later:
            raise ValueError("summary_df is used after the table, so it cannot be made optional safely.")
        indent = source.indent(frame.lineno)
        newline = source.newline
        original = "".join(source.lines[frame.lineno - 1:shown.end_lineno])
        original = "".join(("    " + line) if line.strip() else line for line in original.splitlines(True))
        block = (
            f"{indent}_show_results_table = st.checkbox('Show filtered results table', value=False, "
            f"key=f'review_results_table_visible_{{owner_id}}', help='Turn this on to display the results table. "
            f"Leaving it off makes Checklist Review faster. Filters, charts, downloads and editing still work.'){newline}"
            f"{indent}if _show_results_table:{newline}{original}"
        )
        edits.append((source.starts[frame.lineno - 1], source.line_end(shown), block))
        replacement = ast.parse(textwrap.dedent(block.replace("\r\n", "\n"))).body
        def swap(items=items, frame=frame, shown=shown, nodes=replacement):
            at = items.index(frame)
            items[at:at + 2] = nodes
        actions.append(swap)

    if not edits:
        return source_text, False
    main = functions["main"]
    if helper_nodes:
        edits.append((source.starts[main.lineno - 1], source.starts[main.lineno - 1], source.block(VENUE_TL)))
        actions.append(lambda: tree.body.__setitem__(slice(tree.body.index(main), tree.body.index(main)), helper_nodes))
    for action in actions:
        action()
    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, text in reversed(ordered):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<updates-202612151000>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the requested updates.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Optional results table and venue condition timeline for Checklist Review.")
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
        print("These updates are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-updates-202612151000-{stamp}.bak")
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
