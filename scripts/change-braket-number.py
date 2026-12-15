#!/usr/bin/env python3
# scripts/chnage-braket-number.py
#
# Requires scripts/matrix-filter.py.
# Bracket and horse number matrix: the row labels "Bracket 1" ... "Bracket 8" become just the number, drawn in the
# official bracket colors (1 white/black text, 2 black, 3 red, 4 blue, 5 yellow, 6 green, 7 orange, 8 pink, white text).
# A small "Bracket / Horse" corner label names the axes.
#
# Stop Streamlit before running: python scripts/chnage-braket-number.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
NEW_FN = r'''def _mx_render(owner_id, first, second=None, second_enabled=False):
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
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th style="padding:6px 8px;text-align:center;font-size:11px;color:#94a3b8;white-space:nowrap">Bracket / Horse</th>{head}</tr></thead><tbody>{"".join(body)}{foot}</tbody></table></div>',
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
    if "_mx_render" not in functions:
        raise ValueError("Run scripts/matrix-filter.py first.")
    old = functions["_mx_render"]
    if "bracket_colours" in ast.get_source_segment(source_text, old):
        return source_text, False
    edit = (source.line_start(old), source.line_end(old), source.text_of(NEW_FN, 0))
    tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(NEW_FN).body
    updated = source_text[:edit[0]] + edit[2] + source_text[edit[1]:]
    compile(updated, "<chnage-braket-number>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the matrix update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Show colored bracket numbers in the bracket/horse number matrix.")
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
        print("The bracket colors are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-bracket-colours-{stamp}.bak")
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
