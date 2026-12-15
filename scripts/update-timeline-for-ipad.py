#!/usr/bin/env python3
# scripts/update-timeline-for-ipad.py
#
# Requires scripts/condition-timeline.py and scripts/updates-202612151000.py.
# Condition timelines by distance and by venue: tapping (or clicking) a dot now shows its formatted details
# (date, venue, distance, race, horse, jockey, trainer, odds, finish) in a panel under the chart, which works on
# iPad/touch screens where hover tooltips do not. Each dot gets a larger invisible tap target and a highlight ring.
# PC hover tooltips still work.
#
# Stop Streamlit before running: python scripts/update-timeline-for-ipad.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
TOUCH_HELPERS = r'''# TIMELINE_TOUCH_DETAILS_V1
def _ct_entry_pairs(entry, day, place):
    odds = entry.get("odds")
    distance = entry.get("distance")
    return [
        ("Date", day.isoformat()),
        ("Venue", str(entry.get("venue_name") or "").strip()),
        ("Distance", f"{int(distance)}m" if isinstance(distance, (int, float)) and distance > 0 else ""),
        ("Race", str(entry.get("race_name") or "").strip()),
        ("Horse", str(entry.get("horse_name") or "").strip()),
        ("Jockey", str(entry.get("jockey_name") or "").strip()),
        ("Trainer", str(entry.get("trainer_name") or "").strip()),
        ("Odds", f"{odds:g}" if isinstance(odds, (int, float)) else ""),
        ("Finish", f"{place}" if place is not None else "No finished place recorded"),
    ]


def _ct_info_attr(pairs):
    import json
    from html import escape
    return escape(json.dumps([[label, str(value)] for label, value in pairs if value not in (None, "")], ensure_ascii=False), quote=True)


def _ct_touch_page(heading, legend, svg):
    from html import escape
    script = (
        "(function(){var panel=document.getElementById('info');var svg=document.querySelector('svg');var ring=null;"
        "var hint='Tap a dot to see its details.';panel.textContent=hint;"
        "function clear(){if(ring){ring.remove();ring=null;}panel.textContent=hint;}"
        "function show(el){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(ring){ring.remove();}"
        "ring=document.createElementNS('http://www.w3.org/2000/svg','circle');"
        "ring.setAttribute('cx',el.getAttribute('cx'));ring.setAttribute('cy',el.getAttribute('cy'));ring.setAttribute('r','9');"
        "ring.setAttribute('fill','none');ring.setAttribute('stroke','#fbbf24');ring.setAttribute('stroke-width','2.5');"
        "ring.setAttribute('pointer-events','none');svg.appendChild(ring);"
        "panel.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);panel.appendChild(row);});}"
        "svg.addEventListener('click',function(event){var target=event.target;"
        "if(target&&target.classList&&target.classList.contains('hit')){show(target);}else{clear();}});"
        "})();"
    )
    style = (
        "body{margin:0;padding:8px;background:#111827;color:#f8fafc;font-family:-apple-system,Segoe UI,sans-serif}"
        ".hit{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        "#info{margin-top:8px;padding:10px 12px;border:1px solid #475569;border-radius:10px;background:#1e293b;"
        "min-height:150px;font-size:14px;line-height:1.5;color:#cbd5e1}"
        ".row{display:flex;gap:10px}.key{min-width:76px;color:#94a3b8}.value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>"
            f'<div style="font-weight:700;margin-bottom:4px">{escape(heading)}</div>{legend}{svg}'
            f'<div id="info" role="status" aria-live="polite"></div><script>{script}</script></body></html>')
'''
RENDER_NEW = r'''def _ct_render(owner_id, first, second=None, second_enabled=False):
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
            parts.append(f'<circle class="hit" cx="{x_of(day):.1f}" cy="{y:.1f}" r="11" fill="transparent" data-info="{_ct_info_attr(_ct_entry_pairs(entry, day, place))}"></circle>')
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish (condition paid off)</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower (condition met, no top 3)</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span></div>')
    html = _ct_touch_page("Condition timeline by distance", legend, "".join(parts))
    st.caption(f"{scope}: each dot is a race that met the current conditions, placed by race date and distance. "
               f"Rows on the right show how often races at that distance finished in the top three, so you can decide whether "
               f"a distance matters or can be ignored." + (f" The oldest {trimmed} record(s) are not drawn." if trimmed else ""))
    components.html(html, height=int(height + 90 + 170), scrolling=False)
'''
VENUE_NEW = r'''def _ct_render_venue(owner_id, first, second=None, second_enabled=False):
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
            parts.append(f'<circle class="hit" cx="{x_of(day):.1f}" cy="{y:.1f}" r="11" fill="transparent" data-info="{_ct_info_attr(_ct_entry_pairs(entry, day, place))}"></circle>')
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish (condition paid off)</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower (condition met, no top 3)</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span></div>')
    html = _ct_touch_page("Condition timeline by venue", legend, "".join(parts))
    notes = []
    if trimmed:
        notes.append(f"The oldest {trimmed} record(s) are not drawn.")
    if hidden:
        notes.append(f"{hidden} venue(s) with the fewest races are hidden (25 rows maximum).")
    st.caption(f"{scope}: each dot is a race that met the current conditions, placed by race date and venue. Rows on the right show how often "
               f"races at that venue finished in the top three, so you can decide whether a venue matters or can be ignored. " + " ".join(notes))
    components.html(html, height=int(height + 90 + 170), scrolling=False)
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
    if "_ct_render" not in functions or "_ct_render_venue" not in functions or "main" not in functions:
        raise ValueError("Run scripts/condition-timeline.py and scripts/updates-202612151000.py first.")
    if "_ct_touch_page" in functions:
        return source_text, False
    edits = []
    for name, text in (("_ct_render", RENDER_NEW), ("_ct_render_venue", VENUE_NEW)):
        old = functions[name]
        edits.append((source.line_start(old), source.line_end(old), source.text_of(text, 2)))
        tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(text).body
    main = functions["main"]
    edits.append((source.line_start(main), source.line_start(main), source.text_of(TOUCH_HELPERS, 3)))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(TOUCH_HELPERS).body
    updated = source_text
    for start, end, text in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<update-timeline-for-ipad>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the timeline update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Tap-to-see details for the condition timelines (iPad/touch).")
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
        print("Tap-to-see details are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-timeline-touch-{stamp}.bak")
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
