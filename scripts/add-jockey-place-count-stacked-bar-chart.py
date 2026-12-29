#!/usr/bin/env python3
# scripts/add-jockey-place-count-stacked-bar-chart.py
# Requires scripts/tooltip-for-heatmaps.py.
# Checklist Review: optional "Show jockey place count stacked bar chart" checkbox directly below the
# "Venue, Jockey, Trainer and Stallion Dominance" section. One bar per jockey; every finishing place (1st, 2nd, 3rd ... 18th)
# is its own colored segment, not grouped, so you can see e.g. 10 firsts, 20 seconds and 5 tenths for one jockey.
# Hover/tap a segment for its count and share of that jockey's races. Options: minimum races, maximum jockeys,
# sort order, and 100% bars. Clear All Filters also resets it (when scripts/clear-checkboxes-as-well.py is installed).
# Run with Streamlit stopped: python scripts/add-jockey-place-count-stacked-bar-chart.py app.py   (a verified backup is made)
JP_FN = r'''# JOCKEY_PLACE_COUNT_CHART_V1
def _jp_ordinal(number):
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    return f"{number}" + {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")


def _jp_colour(place):
    if place <= 10:
        return f"hsl({130 - 13 * (place - 1)}, 65%, 42%)"
    return f"hsl(220, 10%, {max(22, 58 - (place - 10) * 4)}%)"


def _jp_attr(pairs):
    import json
    from html import escape
    return escape(json.dumps([[a, b] for a, b in pairs], ensure_ascii=False), quote=True)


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
    counts, skipped = {}, 0
    for entry in records:
        jockey = str(entry.get("jockey_name") or "").strip()
        place = str(entry.get("finished_place") or "").strip()
        if not jockey or not place.isdecimal() or int(place) < 1:
            skipped += 1
            continue
        row = counts.setdefault(jockey, {})
        row[int(place)] = row.get(int(place), 0) + 1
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
                              ("Share of this jockey's races", f"{share:.1%}")])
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

CALL = "_jp_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"


class Text:
    def __init__(self, source):
        self.source = source
        self.newline = "\r\n" if "\r\n" in source else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", source)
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

    def out(self, text):
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def containing_list(parent, statement):
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in ("render_checklist_review_page", "render_review_stacked_count_charts", "main", "_hmt_page"):
        if name not in functions:
            raise ValueError(f"{name} was not found. Run scripts/tooltip-for-heatmaps.py first.")
    if "_jp_render" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    anchors = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
               and isinstance(n.value.func, ast.Name) and n.value.func.id == "render_review_stacked_count_charts"]
    if len(anchors) != 1:
        raise ValueError("The Venue, Jockey, Trainer and Stallion Dominance call was not recognized.")
    anchor = anchors[0]
    edits = []
    eol = text.eol(anchor.end_lineno)
    prefix = "" if text.lines[anchor.end_lineno - 1].endswith(("\n", "\r")) else eol
    position = text.line_end(anchor)
    edits.append((position, position, prefix + text.indent(anchor.lineno) + CALL + eol))
    items = containing_list(parents[anchor], anchor)
    items.insert(items.index(anchor) + 1, ast.parse(CALL).body[0])

    main = functions["main"]
    edits.append((text.starts[main.lineno - 1], text.starts[main.lineno - 1], text.out(JP_FN.strip() + "\n\n\n")))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(JP_FN).body

    reset = functions.get("_cv_reset_review_view")
    if reset is not None:
        segment = "".join(text.lines[reset.lineno - 1:reset.end_lineno])
        changed = segment
        if changed.count('"review_results_table_",') == 1:
            changed = changed.replace('"review_results_table_",', '"review_results_table_", "review_jockey_place_chart_",', 1)
        if changed.count('"review_jockey_venue_jockey_limit_": 20,') == 1:
            changed = changed.replace('"review_jockey_venue_jockey_limit_": 20,',
                                      '"review_jockey_venue_jockey_limit_": 20, "review_jockey_place_chart_minimum_": 3, '
                                      '"review_jockey_place_chart_limit_": 15,', 1)
        if changed != segment:
            edits.append((text.starts[reset.lineno - 1], text.starts[reset.lineno - 1] + len(segment), changed))
            tree.body[tree.body.index(reset)] = ast.parse(changed.replace("\r\n", "\n")).body[0]

    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<add-jockey-place-count-stacked-bar-chart>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the jockey place chart update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add the optional jockey place count stacked bar chart to Checklist Review.")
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
        print("The jockey place chart is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-jockey-place-chart-{stamp}.bak")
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
