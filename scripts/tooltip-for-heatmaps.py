#!/usr/bin/env python3
# scripts/tooltip-for-heatmaps.py
#
# Requires scripts/fix-heatmaps-in-light-mode.py, scripts/tooltip-for-matrix.py and the heatmap scripts.
# Checklist Review: top-three distance, odds and venue heatmaps get a popup on every number (and the venue
# heatmap's win rate and top-3 rate cells): hover with a mouse, or tap/click on touch devices.
# The popup shows (based on the top-three records of that cell): records used, average prize, average days since
# last race, days since the latest top 3, and -- except on the distance heatmap -- average distance (top 3).
# The heatmaps are now drawn in a chart frame (needed for tap handling).
#
# Stop Streamlit before running: python scripts/tooltip-for-heatmaps.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
HELPERS = r'''# HEATMAP_TOOLTIPS_V1
def _hmt_pairs(title, headline, entries, with_distance):
    from datetime import date

    def numbers(key):
        return [e.get(key) for e in entries
                if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]

    def average(key):
        values = numbers(key)
        return sum(values) / len(values) if values else None

    prize, interval, distance = average("prize"), average("interval_days"), average("distance")
    dates = [d for d in (_ct_date(e.get("date_of_race")) for e in entries) if d is not None]
    latest = max(dates, default=None)
    pairs = [("Cell", title)] + list(headline) + [
        ("Top-3 records used", str(len(entries))),
        ("Avg prize (top 3)", f"¥{prize:,.0f}" if prize is not None else "N/A"),
        ("Avg days since last race (top 3)", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Days since latest top 3", f"{(date.today() - latest).days} days ago ({latest.isoformat()})" if latest else "N/A"),
    ]
    if with_distance:
        pairs.append(("Avg distance (top 3)", f"{distance:,.0f} m" if distance is not None else "N/A"))
    return pairs


def _hmt_attr(title, headline, entries, with_distance):
    import json
    from html import escape
    return escape(json.dumps([[a, b] for a, b in _hmt_pairs(title, headline, entries, with_distance)], ensure_ascii=False), quote=True)


def _hmt_page(table):
    script = (
        "(function(){var panel=document.getElementById('info');var body=document.getElementById('info-body');"
        "var close=document.getElementById('info-close');var selected=null;var pinned=false;"
        "function hide(){if(selected){selected.classList.remove('sel');selected=null;}pinned=false;panel.style.display='none';}"
        "function place(el){var r=el.getBoundingClientRect();var w=panel.offsetWidth||280;var h=panel.offsetHeight||220;"
        "var vw=window.innerWidth||document.documentElement.clientWidth||600;var vh=window.innerHeight||document.documentElement.clientHeight||400;"
        "var left=Math.min(Math.max(4,r.left+r.width/2-w/2),Math.max(4,vw-w-4));"
        "var top=r.bottom+6;if(top+h>vh-4){top=r.top-h-6;}top=Math.min(Math.max(4,top),Math.max(4,vh-h-4));"
        "panel.style.left=left+'px';panel.style.top=top+'px';}"
        "function show(el,pin){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(selected){selected.classList.remove('sel');}selected=el;el.classList.add('sel');pinned=!!pin;"
        "body.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);body.appendChild(row);});"
        "panel.style.pointerEvents=pinned?'auto':'none';panel.style.display='block';place(el);}"
        "document.addEventListener('click',function(event){var target=event.target;"
        "var cell=target&&target.closest?target.closest('.cell'):null;"
        "if(cell){show(cell,true);}else if(target===close){hide();}"
        "else if(!(panel.contains&&panel.contains(target))){hide();}});"
        "var canHover=window.matchMedia&&window.matchMedia('(hover: hover)').matches;"
        "if(canHover){document.addEventListener('mouseover',function(event){if(pinned){return;}"
        "var cell=event.target&&event.target.closest?event.target.closest('.cell'):null;if(cell&&cell!==selected){show(cell,false);}});"
        "document.addEventListener('mouseout',function(event){if(pinned){return;}"
        "var next=event.relatedTarget;var cell=next&&next.closest?next.closest('.cell'):null;if(!cell){hide();}});}"
        "})();"
    )
    style = (
        "body{margin:0;padding:4px;background:transparent;color:#0f172a;font-family:-apple-system,Segoe UI,sans-serif}"
        ".cell{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        ".cell.sel{outline:3px solid #f59e0b;outline-offset:-3px}"
        "#info{display:none;position:fixed;z-index:10;width:290px;max-width:calc(100vw - 8px);box-sizing:border-box;"
        "padding:8px 28px 8px 10px;border:1px solid #64748b;border-radius:10px;background:#1e293b;"
        "box-shadow:0 6px 18px rgba(0,0,0,.45);font-size:13px;line-height:1.4;color:#cbd5e1}"
        "#info-close{position:absolute;top:2px;right:4px;width:26px;height:26px;border:0;background:transparent;"
        "color:#94a3b8;font-size:20px;line-height:26px;cursor:pointer;padding:0}"
        ".row{display:flex;gap:8px;padding:1px 0}.key{min-width:112px;max-width:112px;color:#94a3b8}"
        ".value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>{table}"
            '<div id="info" role="dialog" aria-live="polite"><button id="info-close" type="button" aria-label="Close">&times;</button>'
            f'<div id="info-body"></div></div><script>{script}</script></body></html>')
'''
NEW_DRAW = r'''def _hm_draw(title, rows, order, axis_title, groups=None, with_distance=True):
    from html import escape
    import streamlit.components.v1 as components
    groups = groups or {}
    cells = {(row["Place"], row[axis_title]): row for row in rows}
    peak = max([row["Records"] for row in rows] + [1])
    places = ("1st", "2nd", "3rd")
    head = "".join(f'<th style="padding:6px 8px;text-align:center;font-weight:600;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{escape(label)}</th>' for label in order)
    body = []
    for place in places:
        tds = []
        for label in order:
            row = cells.get((place, label), {"Records": 0, "Share": 0.0})
            count = row["Records"]
            alpha = 0.06 + 0.84 * count / peak if count else 0.04
            entries = groups.get((place, label), [])
            extra = ""
            if entries:
                info = _hmt_attr(f"{place} | {label}", [(axis_title, label), ("Place", place), ("Records", f"{count} ({row['Share']:.1%} of top 3)")], entries, with_distance)
                extra = f' class="cell" data-info="{info}"'
            tds.append(f'<td{extra} style="{_hm_cell_style(alpha)};text-align:center;'
                       f'padding:10px 8px;border:1px solid #cbd5e1;min-width:44px">{count if count else ""}</td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{place}</th>{"".join(tds)}</tr>')
    totals = []
    for label in order:
        count = sum(cells.get((place, label), {"Records": 0})["Records"] for place in places)
        entries = [e for place in places for e in groups.get((place, label), [])]
        extra = ""
        if entries:
            info = _hmt_attr(f"Top 3 | {label}", [(axis_title, label), ("Top-3 finishes", str(count))], entries, with_distance)
            extra = f' class="cell" data-info="{info}"'
        totals.append(f'<td{extra} style="text-align:center;padding:6px 8px;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;border-top:2px solid #64748b">{count if count else ""}</td>')
    body.append(f'<tr><th style="padding:6px 10px;text-align:left;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;border-top:2px solid #64748b">Top 3</th>{"".join(totals)}</tr>')
    st.markdown(f"**{escape(title)}**")
    st.caption("Hover (PC) or tap a number for average prize, days since latest top 3 and more.")
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#0f172a">'
        f'<thead><tr><th style="background:#f1f5f9;border:1px solid #cbd5e1"></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    )
    components.html(_hmt_page(table), height=int(max(340, 90 + 48 * (len(places) + 1))), scrolling=False)
'''
NEW_DISTANCE = r'''def _hm_distance(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show top-three distance heatmap", value=False, key=f"review_heatmap_distance_visible_{owner_id}"):
        return
    top3, scope, total = _hm_records(owner_id, "distance", first, second, second_enabled)
    usable = [(e, e.get("distance")) for e in top3 if isinstance(e.get("distance"), (int, float)) and e.get("distance") > 0]
    if not usable:
        st.info("No first-, second- or third-place finishers with a distance match these conditions.")
        return
    mapping, order = _hm_distance_buckets([int(d) for _, d in usable])
    names = {"1": "1st", "2": "2nd", "3": "3rd"}
    counts = {(names[str(e["finished_place"]).strip()], mapping[int(d)]): 0 for e, d in usable}
    for e, d in usable:
        counts[(names[str(e["finished_place"]).strip()], mapping[int(d)])] += 1
    groups = {}
    for e, d in usable:
        groups.setdefault((names[str(e["finished_place"]).strip()], mapping[int(d)]), []).append(e)
    rows = [{"Place": place, "Distance": label, "Records": counts.get((place, label), 0),
             "Share": counts.get((place, label), 0) / len(usable),
             "Label": str(counts.get((place, label), 0)) if counts.get((place, label), 0) else ""}
            for place in ("1st", "2nd", "3rd") for label in order]
    totals = {}
    for (place, label), n in counts.items():
        totals[label] = totals.get(label, 0) + n
    best = max(totals, key=totals.get)
    st.caption(f"{scope}: {len(usable)} top-three finishes of {total} matching records. Most top-three finishes: {best} ({totals[best]}). "
               f"{len(top3) - len(usable)} top-three records without a distance are excluded. Each record is one checklist.")
    _hm_draw("Top-three finishes by distance", rows, order, "Distance", groups=groups, with_distance=False)'''
NEW_ODDS = r'''def _hm_odds(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show top-three odds heatmap", value=False, key=f"review_heatmap_odds_visible_{owner_id}"):
        return
    top3, scope, total = _hm_records(owner_id, "odds", first, second, second_enabled)
    usable = [e for e in top3 if isinstance(e.get("odds"), (int, float)) and e.get("odds") > 0]
    if not usable:
        st.info("No first-, second- or third-place finishers with odds match these conditions.")
        return
    order = [name for _, name in _HM_ODDS_EDGES]
    names = {"1": "1st", "2": "2nd", "3": "3rd"}
    counts = {}
    groups = {}
    for e in usable:
        key = (names[str(e["finished_place"]).strip()], _hm_odds_bucket(float(e["odds"])))
        counts[key] = counts.get(key, 0) + 1
        groups.setdefault(key, []).append(e)
    rows = [{"Place": place, "Odds": label, "Records": counts.get((place, label), 0),
             "Share": counts.get((place, label), 0) / len(usable),
             "Label": str(counts.get((place, label), 0)) if counts.get((place, label), 0) else ""}
            for place in ("1st", "2nd", "3rd") for label in order]
    totals = {}
    for (place, label), n in counts.items():
        totals[label] = totals.get(label, 0) + n
    best = max(totals, key=totals.get)
    st.caption(f"{scope}: {len(usable)} top-three finishes of {total} matching records. Most top-three finishes at odds {best} ({totals[best]}). "
               f"{len(top3) - len(usable)} top-three records without odds are excluded.")
    _hm_draw("Top-three finishes by odds", rows, order, "Odds", groups=groups, with_distance=True)'''
NEW_VENUE = r'''def _hm_venue(owner_id, first, second=None, second_enabled=False):
    from html import escape
    if not st.checkbox("Show top-three venue heatmap", value=False, key=f"review_heatmap_venue_visible_{owner_id}"):
        return
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the venue heatmap", value=False,
                                 key=f"review_heatmap_venue_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum = int(st.number_input("Minimum finished races per venue", min_value=1, max_value=1000, value=3, step=1,
                                  key=f"review_heatmap_venue_minimum_{owner_id}",
                                  help="Venues with fewer finished races are hidden because their rates are unreliable."))
    stats, members = {}, {}
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        if not place.isdecimal():
            continue
        name = str(entry.get("venue_name") or "").strip() or "No venue selected"
        row = stats.setdefault(name, [0, 0, 0, 0])
        row[0] += 1
        if place in ("1", "2", "3"):
            row[int(place)] += 1
            members.setdefault(name, {"1": [], "2": [], "3": []})[place].append(entry)
    shown = {name: row for name, row in stats.items() if row[0] >= minimum}
    scope = "Second filter" if use_second else "First filter"
    if not shown:
        st.info(f"No venue has {minimum} or more finished races under these conditions.")
        return
    ordered = sorted(shown.items(), key=lambda item: (-(sum(item[1][1:]) / item[1][0]), -item[1][0], item[0].casefold()))
    peaks = {"runs": max(row[0] for _, row in ordered), "count": max(max(row[1:]) for _, row in ordered),
             "top3": max(sum(row[1:]) for _, row in ordered)}
    best = ordered[0]
    st.caption(f"{scope}: {len(ordered)} venue(s) with {minimum}+ finished races, sorted by top-three rate. "
               f"Highest: {best[0]} ({sum(best[1][1:]) / best[1][0]:.0%} of {best[1][0]} races). "
               f"{len(stats) - len(shown)} venue(s) hidden. Only records with a finished place are counted.")
    head = "".join(f'<th style="padding:6px 8px;text-align:center;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{label}</th>'
                   for label in ("Races", "1st", "2nd", "3rd", "Top 3", "Win rate", "Top-3 rate"))
    body = []
    for name, (runs, one, two, three) in ordered:
        top3 = one + two + three
        cells = [(runs, str(runs), peaks["runs"]), (one, str(one), peaks["count"]), (two, str(two), peaks["count"]),
                 (three, str(three), peaks["count"]), (top3, str(top3), peaks["top3"]),
                 (one / runs, f"{one / runs:.0%}", 1.0), (top3 / runs, f"{top3 / runs:.0%}", 1.0)]
        by_place = members.get(name, {"1": [], "2": [], "3": []})
        top_entries = by_place["1"] + by_place["2"] + by_place["3"]
        scopes = [top_entries, by_place["1"], by_place["2"], by_place["3"], top_entries, by_place["1"], top_entries]
        tds = []
        for column, ((value, text, peak), entries) in enumerate(zip(cells, scopes)):
            extra = ""
            if entries:
                label = ("Races", "1st", "2nd", "3rd", "Top 3", "Win rate", "Top-3 rate")[column]
                info = _hmt_attr(f"{name} | {label}", [("Venue", name), (label, text), ("Finished races", str(runs))], entries, True)
                extra = f' class="cell" data-info="{info}"'
            tds.append(f'<td{extra} style="{_hm_venue_heat(value, peak)};text-align:center;padding:9px 8px;'
                       f'border:1px solid #cbd5e1;min-width:52px">{escape(text)}</td>')
        tds = "".join(tds)
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{escape(name)}</th>{tds}</tr>')
    import streamlit.components.v1 as components
    st.markdown("**Top-three finishes by venue**")
    st.caption("Hover (PC) or tap a number for average prize, days since latest top 3 and more (based on the venue's top-three records).")
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#0f172a">'
        f'<thead><tr><th style="background:#f1f5f9;border:1px solid #cbd5e1"></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    )
    components.html(_hmt_page(table), height=int(max(340, 90 + 48 * (len(ordered) + 1))), scrolling=False)'''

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
    for name in ("_hm_draw", "_hm_distance", "_hm_odds", "_hm_venue", "_hm_cell_style", "_ct_date"):
        if name not in functions:
            raise ValueError(f"{name} was not found. Run scripts/fix-heatmaps-in-light-mode.py and the heatmap and tooltip scripts first.")
    if "_hmt_page" in functions:
        return source_text, False
    edits = []
    draw = functions["_hm_draw"]
    edits.append((source.line_start(draw), source.line_start(draw), source.text_of(HELPERS, 2)))
    tree.body[tree.body.index(draw):tree.body.index(draw)] = ast.parse(HELPERS).body
    for name, text in (("_hm_draw", NEW_DRAW), ("_hm_distance", NEW_DISTANCE), ("_hm_odds", NEW_ODDS), ("_hm_venue", NEW_VENUE)):
        old = functions[name]
        if "components.html" in ast.get_source_segment(source_text, old):
            raise ValueError(f"{name} was already changed.")
        edits.append((source.line_start(old), source.line_end(old), source.text_of(text, 0)))
        tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(text).body
    updated = source_text
    for start, end, text in sorted(edits, key=lambda item: (item[0], item[1]), reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<tooltip-for-heatmaps>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the heatmap functions.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add hover/tap tooltips to the distance, odds and venue heatmaps.")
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
        print("The heatmap tooltips are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-heatmap-tooltips-{stamp}.bak")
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
