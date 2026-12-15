#!/usr/bin/env python3
# scripts/matrix-filter.py
#
# Requires scripts/updates-202612151000.py (the venue timeline).
# Checklist Review: optional "Show bracket and horse number matrix" checkbox directly below
# "Show condition timeline by venue". Rows = bracket number (y), columns = horse number (x); each cell shows
# top-three finishes / finished races, colored by top-3 rate or top-3 count. Includes bracket and horse totals
# and a minimum-races-per-cell control.
#
# Stop Streamlit before running: python scripts/matrix-filter.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
MX_FN = r'''# BRACKET_HORSE_MATRIX_V1
def _mx_render(owner_id, first, second=None, second_enabled=False):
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
    cells, skipped = {}, 0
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
            tds.append(f'<td title="{escape(tip)}" style="background:{shade(metric)};color:#f8fafc;text-align:center;padding:6px 6px;'
                       f'border:1px solid #1e293b;white-space:nowrap;font-size:12px">{hits}/{runs}<br>'
                       f'<span style="font-size:11px;opacity:.85">{hits / runs:.0%}</span></td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">Bracket {b}</th>{"".join(tds)}'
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
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th></th>{head}</tr></thead><tbody>{"".join(body)}{foot}</tbody></table></div>',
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
    if "_ct_render_venue" not in functions or "render_checklist_review_page" not in functions or "main" not in functions:
        raise ValueError("Run scripts/updates-202612151000.py first.")
    if "_mx_render" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    calls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_ct_render_venue"]
    if len(calls) != 1:
        raise ValueError("The venue timeline call in Checklist Review was not recognized.")
    anchor = calls[0]
    owner = next((n for n in ast.walk(review) if isinstance(n, ast.Name) and n.id == "owner_id"), None)
    if owner is None:
        raise ValueError("The review page does not expose owner_id.")
    text = "_mx_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    container = next(getattr(parents[anchor], f) for f in ("body", "orelse", "finalbody")
                     if isinstance(getattr(parents[anchor], f, None), list) and any(i is anchor for i in getattr(parents[anchor], f)))
    container.insert(container.index(anchor) + 1, ast.parse(text).body[0])
    main = functions["main"]
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(MX_FN).body
    edits = [source.insert_after(anchor, text), (source.starts[main.lineno - 1], source.starts[main.lineno - 1], source.block(MX_FN))]
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<matrix-filter>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the matrix update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add an optional bracket and horse number matrix to Checklist Review.")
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
        print("The matrix is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-matrix-filter-{stamp}.bak")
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
