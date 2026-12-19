#!/usr/bin/env python3
# scripts/tooltip-for-matrix.py
#
# Requires scripts/matrix-filter.py, scripts/chnage-braket-number.py and scripts/jockey-and-venue-matrix.py.
# Bracket/horse-number matrix and jockey/venue matrix: click or tap a cell to open a popup next to it showing
# races, win rate, top-3 rate, average prize, average distance, average days since last race, and the days since
# the latest 3 matching races. Works on iPad/touch (tap) and PC (click); the popup closes with x or by tapping elsewhere.
# The matrices are now drawn in a chart frame (needed for tap handling); their columns scroll sideways if wide.
#
# Stop Streamlit before running: python scripts/tooltip-for-matrix.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
HELPERS = r'''# MATRIX_CELL_POPUP_V1
def _mxp_number(entry, key):
    value = entry.get(key)
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _mxp_pairs(title, entries):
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
    today = date.today()
    days = sorted(((today - d).days for d in (_ct_date(e.get("date_of_race")) for e in entries) if d is not None))[:3]
    return [
        ("Cell", title),
        ("Races", f"{runs} finished"),
        ("Win rate", f"{wins / runs:.0%} ({wins}/{runs})" if runs else "N/A"),
        ("Top 3", f"{hits / runs:.0%} ({hits}/{runs})" if runs else "N/A"),
        ("Avg prize", money(prize) if prize is not None else "N/A"),
        ("Avg distance", f"{distance:,.0f} m" if distance is not None else "N/A"),
        ("Avg days since last race", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Days since latest 3 matches", ", ".join(str(d) for d in days) + " days ago" if days else "N/A"),
    ]


def _mxp_info_attr(title, entries):
    import json
    from html import escape
    return escape(json.dumps([[a, b] for a, b in _mxp_pairs(title, entries)], ensure_ascii=False), quote=True)


def _mxp_page(table):
    script = (
        "(function(){var panel=document.getElementById('info');var body=document.getElementById('info-body');"
        "var close=document.getElementById('info-close');var selected=null;"
        "function hide(){if(selected){selected.classList.remove('sel');selected=null;}panel.style.display='none';}"
        "function place(el){var r=el.getBoundingClientRect();var w=panel.offsetWidth||260;var h=panel.offsetHeight||230;"
        "var vw=window.innerWidth||document.documentElement.clientWidth||600;var vh=window.innerHeight||document.documentElement.clientHeight||400;"
        "var left=Math.min(Math.max(4,r.left+r.width/2-w/2),Math.max(4,vw-w-4));"
        "var top=r.bottom+6;if(top+h>vh-4){top=r.top-h-6;}top=Math.min(Math.max(4,top),Math.max(4,vh-h-4));"
        "panel.style.left=left+'px';panel.style.top=top+'px';}"
        "function show(el){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(selected){selected.classList.remove('sel');}selected=el;el.classList.add('sel');"
        "body.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);body.appendChild(row);});"
        "panel.style.display='block';place(el);}"
        "document.addEventListener('click',function(event){var target=event.target;"
        "var cell=target&&target.closest?target.closest('.cell'):null;"
        "if(cell){show(cell);}else if(target===close){hide();}"
        "else if(!(panel.contains&&panel.contains(target))){hide();}});"
        "})();"
    )
    style = (
        "body{margin:0;padding:8px;background:#111827;color:#f8fafc;font-family:-apple-system,Segoe UI,sans-serif}"
        ".cell{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        ".cell.sel{outline:3px solid #fbbf24;outline-offset:-3px}"
        "#info{display:none;position:fixed;z-index:10;width:270px;max-width:calc(100vw - 8px);box-sizing:border-box;"
        "padding:8px 28px 8px 10px;border:1px solid #64748b;border-radius:10px;background:#1e293b;"
        "box-shadow:0 6px 18px rgba(0,0,0,.55);font-size:13px;line-height:1.4;color:#cbd5e1}"
        "#info-close{position:absolute;top:2px;right:4px;width:26px;height:26px;border:0;background:transparent;"
        "color:#94a3b8;font-size:20px;line-height:26px;cursor:pointer;padding:0}"
        ".row{display:flex;gap:8px;padding:1px 0}.key{min-width:96px;max-width:96px;color:#94a3b8}"
        ".value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>{table}"
            '<div id="info" role="dialog" aria-live="polite"><button id="info-close" type="button" aria-label="Close">&times;</button>'
            f'<div id="info-body"></div></div><script>{script}</script></body></html>')
'''
MX_NEW = r'''def _mx_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show bracket and horse number matrix", value=False, key=f"review_matrix_visible_{owner_id}"):
        return
    from html import escape
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the matrix", value=False,
                                 key=f"review_matrix_second_{owner_id}")
    records = second if use_second and second is not None else first
    mode_col, minimum_col = st.columns(2)
    with mode_col:
        mode = st.radio("Color by", ["Top-3 rate", "Top-3 count"], horizontal=True, key=f"review_matrix_mode_{owner_id}")
    with minimum_col:
        minimum = int(st.number_input("Minimum finished races per cell", min_value=1, max_value=1000, value=1, step=1,
                                      key=f"review_matrix_minimum_{owner_id}",
                                      help="Cells with fewer finished races are left blank because their rates are unreliable."))
    bracket_colours = {1: ("#ffffff", "#000000"), 2: ("#222222", "#ffffff"), 3: ("#dc3c3c", "#ffffff"), 4: ("#2d52aa", "#ffffff"),
                       5: ("#e4c93a", "#ffffff"), 6: ("#58ae49", "#ffffff"), 7: ("#de8a27", "#ffffff"), 8: ("#dd6179", "#ffffff")}
    cells, members, skipped = {}, {}, 0
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        try:
            bracket = int(entry.get("bracket_number"))
            horse_number = int(entry.get("horse_number"))
        except (TypeError, ValueError):
            skipped += 1
            continue
        if not place.isdecimal() or bracket <= 0 or horse_number <= 0:
            skipped += 1
            continue
        cell = cells.setdefault((bracket, horse_number), [0, 0, 0, 0])
        members.setdefault((bracket, horse_number), []).append(entry)
        cell[0] += 1
        if place in ("1", "2", "3"):
            cell[int(place)] += 1
    scope = "Second filter" if use_second else "First filter"
    if not cells:
        st.info("No finished races with both a bracket number and a horse number match the current conditions.")
        return
    brackets = list(range(1, max(b for b, _ in cells) + 1))
    numbers = list(range(1, min(max(n for _, n in cells), 30) + 1))
    visible = {key: value for key, value in cells.items() if value[0] >= minimum and key[1] in numbers}
    row_totals = {b: [0, 0] for b in brackets}
    col_totals = {n: [0, 0] for n in numbers}
    for (b, n), value in cells.items():
        if n in col_totals:
            row_totals[b][0] += value[0]
            row_totals[b][1] += sum(value[1:])
            col_totals[n][0] += value[0]
            col_totals[n][1] += sum(value[1:])
    rates = [sum(v[1:]) / v[0] for v in visible.values()]
    counts = [sum(v[1:]) for v in visible.values()]
    peak = max(rates if mode == "Top-3 rate" else counts, default=0)

    def shade(value):
        alpha = 0.06 + 0.84 * (value / peak if peak else 0.0) if value else 0.06
        return f"rgba(59,130,246,{alpha:.2f})"

    def total_cell(runs, hits):
        text = f"{hits}/{runs}<br><span style='font-size:11px;opacity:.8'>{hits / runs:.0%}</span>" if runs else "&middot;"
        return (f'<td style="background:#0f172a;color:#cbd5e1;text-align:center;padding:6px 6px;border:1px solid #1e293b;'
                f'white-space:nowrap;font-size:12px">{text}</td>')

    head = "".join(f'<th style="padding:6px 6px;text-align:center;min-width:44px">{n}</th>' for n in numbers)
    head += '<th style="padding:6px 8px;text-align:center;white-space:nowrap">Bracket total</th>'
    body = []
    for b in brackets:
        tds = []
        for n in numbers:
            value = visible.get((b, n))
            if value is None:
                tds.append('<td style="background:#0f172a;color:#475569;text-align:center;border:1px solid #1e293b">&middot;</td>')
                continue
            runs, hits = value[0], sum(value[1:])
            metric = hits / runs if mode == "Top-3 rate" else hits
            tip = f"Bracket {b}, horse {n}: {hits} of {runs} in top 3 ({hits / runs:.0%}); 1st {value[1]}, 2nd {value[2]}, 3rd {value[3]}"
            info = _mxp_info_attr(f"Bracket {b}, horse {n}", members[(b, n)])
            tds.append(f'<td class="cell" data-info="{info}" title="{escape(tip)}" style="background:{shade(metric)};color:#f8fafc;text-align:center;padding:6px 6px;'
                       f'border:1px solid #1e293b;white-space:nowrap;font-size:12px">{hits}/{runs}<br>'
                       f'<span style="font-size:11px;opacity:.85">{hits / runs:.0%}</span></td>')
        background, colour = bracket_colours.get(b, ("#334155", "#ffffff"))
        body.append(f'<tr><th title="Bracket {b}" style="background:{background};color:{colour};text-align:center;padding:6px 14px;'
                    f'font-size:15px;border:1px solid #1e293b">{b}</th>{"".join(tds)}'
                    f'{total_cell(*row_totals[b])}</tr>')
    foot = "".join(total_cell(*col_totals[n]) for n in numbers)
    foot = f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">Horse total</th>{foot}<td></td></tr>'
    best = max(visible.items(), key=lambda item: (sum(item[1][1:]) / item[1][0], item[1][0]), default=None)
    note = ""
    if best is not None:
        note = (f" Highest rate: bracket {best[0][0]}, horse {best[0][1]} "
                f"({sum(best[1][1:]) / best[1][0]:.0%} of {best[1][0]} races).")
    st.caption(f"{scope}: rows are brackets, columns are horse numbers, and each cell shows top-three finishes / finished races. "
               f"Darker cells are higher by {mode.lower()}.{note}"
               + (f" {skipped} record(s) without a finished place, bracket or horse number are not counted." if skipped else ""))
    st.markdown("**Top-three finishes by bracket and horse number**")
    st.caption("Tap or click a cell for win rate, average prize, average distance and race timing.")
    import streamlit.components.v1 as components
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th style="padding:6px 8px;text-align:center;font-size:11px;color:#94a3b8;white-space:nowrap">Bracket / Horse</th>{head}</tr></thead><tbody>{"".join(body)}{foot}</tbody></table></div>'
    )
    components.html(_mxp_page(table), height=int(max(300, 90 + 52 * (len(brackets) + 2))), scrolling=False)
'''
JV_NEW = r'''def _jv_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show jockey and venue matrix", value=False, key=f"review_jockey_venue_visible_{owner_id}"):
        return
    from html import escape
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the jockey and venue matrix", value=False,
                                 key=f"review_jockey_venue_second_{owner_id}")
    records = second if use_second and second is not None else first
    mode_col, cell_col, jockey_col, limit_col = st.columns(4)
    with mode_col:
        mode = st.radio("Color by", ["Top-3 rate", "Top-3 count"], key=f"review_jockey_venue_mode_{owner_id}")
    with cell_col:
        minimum = int(st.number_input("Minimum races per cell", min_value=1, max_value=1000, value=1, step=1,
                                      key=f"review_jockey_venue_cell_minimum_{owner_id}",
                                      help="Cells with fewer finished races are left blank because their rates are unreliable."))
    with jockey_col:
        jockey_minimum = int(st.number_input("Minimum races per jockey", min_value=1, max_value=1000, value=3, step=1,
                                             key=f"review_jockey_venue_jockey_minimum_{owner_id}"))
    with limit_col:
        jockey_limit = int(st.number_input("Maximum jockeys shown", min_value=1, max_value=200, value=20, step=1,
                                           key=f"review_jockey_venue_jockey_limit_{owner_id}"))
    cells, members, skipped = {}, {}, 0
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        jockey = str(entry.get("jockey_name") or "").strip()
        venue = str(entry.get("venue_name") or "").strip()
        if not place.isdecimal() or not jockey or not venue:
            skipped += 1
            continue
        cell = cells.setdefault((jockey, venue), [0, 0, 0, 0])
        members.setdefault((jockey, venue), []).append(entry)
        cell[0] += 1
        if place in ("1", "2", "3"):
            cell[int(place)] += 1
    scope = "Second filter" if use_second else "First filter"
    if not cells:
        st.info("No finished races with both a jockey and a venue match the current conditions.")
        return
    jockey_totals, venue_totals = {}, {}
    for (jockey, venue), value in cells.items():
        for totals, key in ((jockey_totals, jockey), (venue_totals, venue)):
            row = totals.setdefault(key, [0, 0])
            row[0] += value[0]
            row[1] += sum(value[1:])
    eligible = [j for j, total in jockey_totals.items() if total[0] >= jockey_minimum]
    jockeys = sorted(eligible, key=lambda j: (-jockey_totals[j][0], j.casefold()))[:jockey_limit]
    if not jockeys:
        st.info(f"No jockey has {jockey_minimum} or more finished races under these conditions.")
        return
    shown = set(jockeys)
    venues = sorted(venue_totals, key=lambda v: (-venue_totals[v][0], v.casefold()))[:15]
    visible = {key: value for key, value in cells.items() if key[0] in shown and key[1] in venues and value[0] >= minimum}
    jockey_shown = {j: [sum(cells[(j, v)][0] for v in venues if (j, v) in cells),
                        sum(sum(cells[(j, v)][1:]) for v in venues if (j, v) in cells)] for j in jockeys}
    venue_shown = {v: [sum(cells[(j, v)][0] for j in jockeys if (j, v) in cells),
                       sum(sum(cells[(j, v)][1:]) for j in jockeys if (j, v) in cells)] for v in venues}
    rates = [sum(v[1:]) / v[0] for v in visible.values()]
    counts = [sum(v[1:]) for v in visible.values()]
    peak = max(rates if mode == "Top-3 rate" else counts, default=0)

    def shade(value):
        alpha = 0.06 + 0.84 * (value / peak if peak else 0.0) if value else 0.06
        return f"rgba(59,130,246,{alpha:.2f})"

    def total_cell(runs, hits):
        text = f"{hits}/{runs}<br><span style='font-size:11px;opacity:.8'>{hits / runs:.0%}</span>" if runs else "&middot;"
        return (f'<td style="background:#0f172a;color:#cbd5e1;text-align:center;padding:6px 6px;border:1px solid #1e293b;'
                f'white-space:nowrap;font-size:12px">{text}</td>')

    head = "".join(f'<th style="padding:6px 8px;text-align:center;white-space:nowrap;font-size:12px">{escape(v)}</th>' for v in venues)
    head += '<th style="padding:6px 8px;text-align:center;white-space:nowrap;font-size:12px">Jockey total</th>'
    body = []
    for jockey in jockeys:
        tds = []
        for venue in venues:
            value = visible.get((jockey, venue))
            if value is None:
                tds.append('<td style="background:#0f172a;color:#475569;text-align:center;border:1px solid #1e293b">&middot;</td>')
                continue
            runs, hits = value[0], sum(value[1:])
            metric = hits / runs if mode == "Top-3 rate" else hits
            tip = f"{jockey} at {venue}: {hits} of {runs} in top 3 ({hits / runs:.0%}); 1st {value[1]}, 2nd {value[2]}, 3rd {value[3]}"
            info = _mxp_info_attr(f"{jockey} at {venue}", members[(jockey, venue)])
            tds.append(f'<td class="cell" data-info="{info}" title="{escape(tip)}" style="background:{shade(metric)};color:#f8fafc;text-align:center;padding:6px 8px;'
                       f'border:1px solid #1e293b;white-space:nowrap;font-size:12px">{hits}/{runs}<br>'
                       f'<span style="font-size:11px;opacity:.85">{hits / runs:.0%}</span></td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;font-size:13px">{escape(jockey)}</th>'
                    f'{"".join(tds)}{total_cell(*jockey_shown[jockey])}</tr>')
    foot = "".join(total_cell(*venue_shown[v]) for v in venues)
    foot = f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">Venue total</th>{foot}<td></td></tr>'
    best = max(visible.items(), key=lambda item: (sum(item[1][1:]) / item[1][0], item[1][0]), default=None)
    notes = []
    if best is not None:
        notes.append(f"Highest rate: {best[0][0]} at {best[0][1]} ({sum(best[1][1:]) / best[1][0]:.0%} of {best[1][0]} races).")
    if len(eligible) > len(jockeys):
        notes.append(f"{len(eligible) - len(jockeys)} more jockey(s) not shown (limit {jockey_limit}).")
    if len(venue_totals) > len(venues):
        notes.append(f"{len(venue_totals) - len(venues)} venue(s) with the fewest races not shown (15 columns maximum).")
    if skipped:
        notes.append(f"{skipped} record(s) without a finished place, jockey or venue are not counted.")
    st.caption(f"{scope}: rows are jockeys (most races first), columns are venues, and each cell shows top-three finishes / finished races. "
               f"Darker cells are higher by {mode.lower()}. " + " ".join(notes))
    st.markdown("**Top-three finishes by jockey and venue**")
    st.caption("Tap or click a cell for win rate, average prize, average distance and race timing.")
    import streamlit.components.v1 as components
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th style="padding:6px 8px;text-align:center;font-size:11px;color:#94a3b8;white-space:nowrap">Jockey / Venue</th>{head}</tr></thead>'
        f'<tbody>{"".join(body)}{foot}</tbody></table></div>'
    )
    components.html(_mxp_page(table), height=int(max(300, 90 + 52 * (len(jockeys) + 2))), scrolling=False)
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
    if any(name not in functions for name in ("_mx_render", "_jv_render", "_ct_date", "main")):
        raise ValueError("Run scripts/matrix-filter.py and scripts/jockey-and-venue-matrix.py first.")
    if "_mxp_page" in functions:
        return source_text, False
    edits = []
    for name, text in (("_mx_render", MX_NEW), ("_jv_render", JV_NEW)):
        old = functions[name]
        edits.append((source.line_start(old), source.line_end(old), source.text_of(text, 2)))
        tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(text).body
    main = functions["main"]
    edits.append((source.line_start(main), source.line_start(main), source.text_of(HELPERS, 3)))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(HELPERS).body
    updated = source_text
    for start, end, text in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<tooltip-for-matrix>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the matrix update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Click or tap a matrix cell to see its statistics.")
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
        print("The matrix cell popups are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-matrix-popup-{stamp}.bak")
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
