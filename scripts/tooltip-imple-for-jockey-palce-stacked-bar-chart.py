#!/usr/bin/env python3
# scripts/tooltip-imple-for-jockey-palce-stacked-bar-chart.py
# Requires scripts/add-jockey-place-count-stacked-bar-chart.py.
# Jockey place count stacked bar chart: each segment's popup now also shows average prize, average weight (horse weight),
# average distance, average days since last race, and the last occurrence ("nn days ago" with its date) of that
# jockey finishing in that place. Values come from the races in that segment; "N/A" when no race has the data.
# Run with Streamlit stopped: python scripts/tooltip-imple-for-jockey-palce-stacked-bar-chart.py app.py   (a verified backup is made)
NEW_BLOCK = r'''def _jp_stats(entries):
    from datetime import date

    def average(key):
        values = [e.get(key) for e in entries if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]
        return sum(values) / len(values) if values else None

    prize, weight, distance, interval = average("prize"), average("horse_weight"), average("distance"), average("interval_days")
    dates = [d for d in (_ct_date(e.get("date_of_race")) for e in entries) if d is not None]
    latest = max(dates, default=None)
    return [
        ("Avg prize", f"¥{prize:,.0f}" if prize is not None else "N/A"),
        ("Avg weight", f"{weight:,.1f} kg" if weight is not None else "N/A"),
        ("Avg distance", f"{distance:,.0f} m" if distance is not None else "N/A"),
        ("Avg days since last race", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Last occurrence", f"{(date.today() - latest).days} days ago ({latest.isoformat()})" if latest else "N/A"),
    ]


def _jp_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show jockey place count stacked bar chart", value=False, key=f"review_jockey_place_chart_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the jockey place chart", value=False,
                                 key=f"review_jockey_place_chart_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum_col, limit_col, sort_col = st.columns(3)
    with minimum_col:
        minimum = int(st.number_input("Minimum races per jockey", min_value=1, max_value=1000, value=3, step=1,
                                      key=f"review_jockey_place_chart_minimum_{owner_id}"))
    with limit_col:
        limit = int(st.number_input("Maximum jockeys shown", min_value=1, max_value=100, value=15, step=1,
                                    key=f"review_jockey_place_chart_limit_{owner_id}"))
    with sort_col:
        order = st.selectbox("Sort jockeys by", ["Most races", "Most 1st places", "Highest top-3 rate"],
                             key=f"review_jockey_place_chart_sort_{owner_id}")
    percent = st.checkbox("Show each bar as a percentage of that jockey's races", value=False,
                          key=f"review_jockey_place_chart_percent_{owner_id}")
    counts, members, skipped = {}, {}, 0
    for entry in records:
        jockey = str(entry.get("jockey_name") or "").strip()
        place = str(entry.get("finished_place") or "").strip()
        if not jockey or not place.isdecimal() or int(place) < 1:
            skipped += 1
            continue
        row = counts.setdefault(jockey, {})
        row[int(place)] = row.get(int(place), 0) + 1
        members.setdefault((jockey, int(place)), []).append(entry)
    scope = "Second filter" if use_second else "First filter"
    totals = {j: sum(row.values()) for j, row in counts.items()}
    eligible = [j for j in counts if totals[j] >= minimum]
    keys = {"Most races": lambda j: (-totals[j], j.casefold()),
            "Most 1st places": lambda j: (-counts[j].get(1, 0), -totals[j], j.casefold()),
            "Highest top-3 rate": lambda j: (-sum(counts[j].get(p, 0) for p in (1, 2, 3)) / totals[j], -totals[j], j.casefold())}
    jockeys = sorted(eligible, key=keys[order])[:limit]
    if not jockeys:
        st.info(f"No jockey has {minimum} or more finished races under these conditions.")
        return
    places = sorted({p for j in jockeys for p in counts[j]})
    left, right, top, row_height, bar_height = 150, 90, 44, 34, 24
    width = 960
    height = top + row_height * len(jockeys) + 28
    plot = width - left - right
    scale = plot / max(totals[j] for j in jockeys) if not percent else None
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="Jockey place counts"><rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
             'fill="#f8fafc" stroke="#cbd5e1"/>']
    x = left
    for place in places:
        label = _jp_ordinal(place)
        parts.append(f'<rect x="{x}" y="12" width="12" height="12" rx="2" fill="{_jp_colour(place)}"/>'
                     f'<text x="{x + 16}" y="22" font-size="11" fill="#0f172a">{label}</text>')
        x += 16 + 7 * len(label) + 14
    for row, jockey in enumerate(jockeys):
        y = top + row * row_height
        total = totals[jockey]
        name = jockey if len(jockey) <= 19 else jockey[:18] + "…"
        parts.append(f'<text x="{left - 8}" y="{y + bar_height / 2 + 4}" text-anchor="end" font-size="12" fill="#0f172a">'
                     f'<title>{escape(jockey)}</title>{escape(name)}</text>')
        cursor = left
        for place in places:
            count = counts[jockey].get(place, 0)
            if not count:
                continue
            seg = plot * count / total if percent else count * scale
            share = count / total
            info = _jp_attr([("Jockey", jockey), ("Place", _jp_ordinal(place)), ("Count", f"{count} of {total} races"),
                              ("Share of this jockey's races", f"{share:.1%}")]
                             + _jp_stats(members[(jockey, place)]))
            parts.append(f'<rect class="cell" x="{cursor:.1f}" y="{y}" width="{max(seg, 0.5):.1f}" height="{bar_height}" '
                         f'fill="{_jp_colour(place)}" stroke="#ffffff" stroke-width="1" data-info="{info}">'
                         f'<title>{escape(jockey)}: {_jp_ordinal(place)} place x {count}</title></rect>')
            if seg >= 20:
                parts.append(f'<text x="{cursor + seg / 2:.1f}" y="{y + bar_height / 2 + 4}" text-anchor="middle" font-size="11" '
                             f'fill="#ffffff" pointer-events="none">{count}</text>')
            cursor += seg
        parts.append(f'<text x="{width - right + 8}" y="{y + bar_height / 2 + 4}" font-size="11" fill="#475569">{total} races</text>')
    parts.append("</svg>")
    page = _hmt_page("".join(parts)).replace("</style>", ".cell.sel{stroke:#f59e0b;stroke-width:3px}</style>", 1)
    notes = []
    if len(eligible) > len(jockeys):
        notes.append(f"{len(eligible) - len(jockeys)} more jockey(s) not shown (limit {limit}).")
    if skipped:
        notes.append(f"{skipped} record(s) without a jockey or a finished place number are not counted.")
    st.caption(f"{scope}: one bar per jockey, one colored segment per finishing place (every place is shown separately, nothing is "
               "grouped). " + ("Bars are scaled to each jockey's own races. " if percent else "Bar length is the number of races. ")
               + "Hover or tap a segment for its count and share. " + " ".join(notes))
    components.html(page, height=int(max(340, height + 30)), scrolling=False)
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile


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

    def out(self, text):
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "_jp_render" not in functions or "_ct_date" not in functions:
        raise ValueError("Run scripts/add-jockey-place-count-stacked-bar-chart.py first.")
    if "_jp_stats" in functions:
        return source_text, False
    old = functions["_jp_render"]
    start, end = text.span(old)
    updated = source_text[:start] + text.out(NEW_BLOCK.strip()) + source_text[end:]
    tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(NEW_BLOCK).body
    compile(updated, "<tooltip-for-jockey-place-chart>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the jockey place chart.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="More details in the jockey place chart tooltip.")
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
        print("The jockey place chart tooltip details are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-jockey-place-tooltip-{stamp}.bak")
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
