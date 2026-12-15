#!/usr/bin/env python3
# scripts/condition-timeline.py
#
# Requires the earlier prize-over-time chart (scripts/fix-prize-over-time.py) and the Checklist Review scripts.
# Checklist Review: optional "Show condition timeline by distance" checkbox directly below "Show prize over time".
# Each dot is a race that met the current filter conditions, placed by race date (x) and distance (y);
# green = top-three finish, grey = 4th or lower, hollow = no finished place. Each distance row shows its top-three rate.
#
# Stop Streamlit before running: python scripts/condition-timeline.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
CT_FN = r'''# CONDITION_TIMELINE_V1
def _ct_date(value):
    parser = globals().get("parse_race_date")
    if callable(parser):
        return parser(value)
    from datetime import date
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _ct_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show condition timeline by distance", value=False, key=f"review_condition_timeline_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the condition timeline", value=False,
                                 key=f"review_condition_timeline_second_{owner_id}")
    records = second if use_second and second is not None else first
    points = []
    for entry in records:
        day = _ct_date(entry.get("date_of_race"))
        distance = entry.get("distance")
        if day is None or not isinstance(distance, (int, float)) or distance <= 0:
            continue
        place = str(entry.get("finished_place") or "").strip()
        points.append((day, int(distance), int(place) if place.isdecimal() else None, entry))
    scope = "Second filter" if use_second else "First filter"
    if not points:
        st.info("No dated records with a distance match the current conditions.")
        return
    points.sort(key=lambda item: item[0])
    cap = 3000
    trimmed = max(0, len(points) - cap)
    points = points[-cap:]
    distances = sorted({p[1] for p in points})
    left, right, top, bottom, band = 70, 150, 16, 34, 44
    width, height = 940, top + bottom + band * len(distances)
    plot = width - left - right
    first_day, last_day = points[0][0], points[-1][0]
    span = max((last_day - first_day).days, 1)
    x_of = lambda day: left + plot * ((day - first_day).days / span if span else 0.5)
    rows = {distance: index for index, distance in enumerate(distances)}
    groups = {}
    for day, distance, place, entry in points:
        groups.setdefault((distance, day), []).append((place, entry))
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" role="img" '
             f'aria-label="Timeline of races by distance">']
    summary = {distance: [0, 0, 0] for distance in distances}
    for (distance, day), items in groups.items():
        for place, _ in items:
            summary[distance][0] += 1
            if place is not None:
                summary[distance][1] += 1
                summary[distance][2] += 1 if place <= 3 else 0
    for distance, index in rows.items():
        y = top + band * index + band / 2
        runs, finished, hits = summary[distance]
        rate = f"{hits}/{finished} top 3 ({hits / finished:.0%})" if finished else "no finished places"
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="#334155" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#f8fafc" font-size="12">{distance}m</text>')
        parts.append(f'<text x="{width - right + 10}" y="{y + 4:.1f}" fill="#cbd5e1" font-size="11">{escape(rate)}</text>')
    for step in range(6):
        day = first_day.fromordinal(first_day.toordinal() + round(span * step / 5))
        x = x_of(day)
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{height - bottom + 6}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 10}" text-anchor="middle" fill="#cbd5e1" font-size="11">{day.strftime("%Y-%m-%d")}</text>')
    for (distance, day), items in sorted(groups.items(), key=lambda item: item[0][1]):
        count = len(items)
        for index, (place, entry) in enumerate(sorted(items, key=lambda item: (item[0] is None, item[0] or 0))):
            y = top + band * rows[distance] + band / 2 + (index - (count - 1) / 2) * min(8, (band - 12) / max(count, 1))
            colour = "#34d399" if place is not None and place <= 3 else ("#94a3b8" if place is not None else "none")
            stroke = "#f8fafc" if place is None else "#0f172a"
            label = f"{day.isoformat()} | {distance}m | " + (f"finished {place}" if place is not None else "no finished place")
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
            f'<div style="font-weight:700;margin-bottom:4px">Condition timeline by distance</div>{legend}{"".join(parts)}</body></html>')
    st.caption(f"{scope}: each dot is a race that met the current conditions, placed by race date and distance. "
               f"Rows on the right show how often races at that distance finished in the top three, so you can decide whether "
               f"a distance matters or can be ignored." + (f" The oldest {trimmed} record(s) are not drawn." if trimmed else ""))
    components.html(html, height=int(height + 90), scrolling=False)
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

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def insert_after(self, statement, text):
        eol = self.eol(statement.end_lineno)
        prefix = "" if self.lines[statement.end_lineno - 1].endswith(("\n", "\r")) else eol
        position = self.starts[statement.end_lineno - 1] + len(self.lines[statement.end_lineno - 1])
        return (position, position, prefix + self.indent(statement.lineno) + text + eol)

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "_crp_render_trend" not in functions or "render_checklist_review_page" not in functions or "main" not in functions:
        raise ValueError("The prize-over-time chart was not found. Install the earlier prize-over-time and review scripts first.")
    if "_ct_render" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    calls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_crp_render_trend"]
    if len(calls) != 1:
        raise ValueError("The prize-over-time call in Checklist Review was not recognized.")
    anchor = calls[0]
    owner = next((n for n in ast.walk(review) if isinstance(n, ast.Name) and n.id == "owner_id"), None)
    if owner is None:
        raise ValueError("The review page does not expose owner_id.")
    text = "_ct_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    container = next(getattr(parents[anchor], f) for f in ("body", "orelse", "finalbody")
                     if isinstance(getattr(parents[anchor], f, None), list) and any(i is anchor for i in getattr(parents[anchor], f)))
    container.insert(container.index(anchor) + 1, ast.parse(text).body[0])
    main = functions["main"]
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(CT_FN).body
    edits = [source.insert_after(anchor, text), (source.starts[main.lineno - 1], source.starts[main.lineno - 1], source.block(CT_FN))]
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<condition-timeline>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the condition timeline update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add an optional condition timeline by distance to Checklist Review.")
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
        print("The condition timeline is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-condition-timeline-{stamp}.bak")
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
