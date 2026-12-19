#!/usr/bin/env python3
# scripts/jockey-and-venue-matrix.py
#
# Requires scripts/matrix-filter.py (the bracket and horse number matrix).
# Checklist Review: optional "Show jockey and venue matrix" checkbox directly below
# "Show bracket and horse number matrix". Rows = jockeys (most races first), columns = venues; each cell shows
# top-three finishes / finished races, colored by top-3 rate or count, with jockey and venue totals.
# Controls: minimum races per cell, minimum races per jockey (default 3), maximum jockeys shown (default 20).
#
# Stop Streamlit before running: python scripts/jockey-and-venue-matrix.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
JV_FN = r'''# JOCKEY_VENUE_MATRIX_V1
def _jv_render(owner_id, first, second=None, second_enabled=False):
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
    cells, skipped = {}, 0
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        jockey = str(entry.get("jockey_name") or "").strip()
        venue = str(entry.get("venue_name") or "").strip()
        if not place.isdecimal() or not jockey or not venue:
            skipped += 1
            continue
        cell = cells.setdefault((jockey, venue), [0, 0, 0, 0])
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
            tds.append(f'<td title="{escape(tip)}" style="background:{shade(metric)};color:#f8fafc;text-align:center;padding:6px 8px;'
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
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th style="padding:6px 8px;text-align:center;font-size:11px;color:#94a3b8;white-space:nowrap">Jockey / Venue</th>{head}</tr></thead>'
        f'<tbody>{"".join(body)}{foot}</tbody></table></div>',
        unsafe_allow_html=True,
    )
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
    if "_mx_render" not in functions or "render_checklist_review_page" not in functions or "main" not in functions:
        raise ValueError("Run scripts/matrix-filter.py first.")
    if "_jv_render" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    calls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_mx_render"]
    if len(calls) != 1:
        raise ValueError("The bracket and horse number matrix call in Checklist Review was not recognized.")
    anchor = calls[0]
    owner = next((n for n in ast.walk(review) if isinstance(n, ast.Name) and n.id == "owner_id"), None)
    if owner is None:
        raise ValueError("The review page does not expose owner_id.")
    text = "_jv_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    container = next(getattr(parents[anchor], f) for f in ("body", "orelse", "finalbody")
                     if isinstance(getattr(parents[anchor], f, None), list) and any(i is anchor for i in getattr(parents[anchor], f)))
    container.insert(container.index(anchor) + 1, ast.parse(text).body[0])
    main = functions["main"]
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(JV_FN).body
    edits = [source.insert_after(anchor, text), (source.starts[main.lineno - 1], source.starts[main.lineno - 1], source.block(JV_FN))]
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<jockey-and-venue-matrix>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the matrix update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add an optional jockey and venue matrix to Checklist Review.")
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
        print("The jockey and venue matrix is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-jockey-venue-matrix-{stamp}.bak")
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
