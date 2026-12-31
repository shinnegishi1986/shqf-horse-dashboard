#!/usr/bin/env python3
# scripts/trainer-and-stallion-place-count-stacked-bar-chart.py
# Requires scripts/add-jockey-place-count-stacked-bar-chart.py, scripts/tooltip-imple-for-jockey-palce-stacked-bar-chart.py
# and the Clear All Filters checkbox scripts (scripts/clear-checkboxes-as-well.py, scripts/fix-clear-checkboxes.py).
# Checklist Review: two more optional charts directly below the jockey place count chart -- "Show trainer place count stacked
# bar chart" and "Show stallion place count stacked bar chart". Same layout, controls (minimum races, maximum shown, sort,
# 100% bars), second-filter option, and the same hover/tap tooltip contents as the jockey chart (count, share, average prize,
# weight, distance, days since last race, last occurrence). Clear All Filters unchecks them and resets their numbers.
# Run with Streamlit stopped: python scripts/trainer-and-stallion-place-count-stacked-bar-chart.py app.py   (a verified backup is made)
PC_FN = r'''# TRAINER_STALLION_PLACE_COUNT_CHART_V1
def _pc_render(owner_id, first, second=None, second_enabled=False, kind="trainer"):
    noun, plural = kind, kind + "s"
    key_base = f"review_{kind}_place_chart"
    if not st.checkbox(f"Show {noun} place count stacked bar chart", value=False, key=f"{key_base}_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox(f"Use second-filter results for the {noun} place chart", value=False,
                                 key=f"{key_base}_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum_col, limit_col, sort_col = st.columns(3)
    with minimum_col:
        minimum = int(st.number_input(f"Minimum races per {noun}", min_value=1, max_value=1000, value=3, step=1,
                                      key=f"{key_base}_minimum_{owner_id}"))
    with limit_col:
        limit = int(st.number_input(f"Maximum {plural} shown", min_value=1, max_value=100, value=15, step=1,
                                    key=f"{key_base}_limit_{owner_id}"))
    with sort_col:
        order = st.selectbox(f"Sort {plural} by", ["Most races", "Most 1st places", "Highest top-3 rate"],
                             key=f"{key_base}_sort_{owner_id}")
    percent = st.checkbox(f"Show each bar as a percentage of that {noun}'s races", value=False,
                          key=f"{key_base}_percent_{owner_id}")
    counts, members, skipped = {}, {}, 0
    for entry in records:
        name_value = str(entry.get(f"{kind}_name") or "").strip()
        place = str(entry.get("finished_place") or "").strip()
        if not name_value or not place.isdecimal() or int(place) < 1:
            skipped += 1
            continue
        row = counts.setdefault(name_value, {})
        row[int(place)] = row.get(int(place), 0) + 1
        members.setdefault((name_value, int(place)), []).append(entry)
    scope = "Second filter" if use_second else "First filter"
    totals = {n: sum(row.values()) for n, row in counts.items()}
    eligible = [n for n in counts if totals[n] >= minimum]
    keys = {"Most races": lambda n: (-totals[n], n.casefold()),
            "Most 1st places": lambda n: (-counts[n].get(1, 0), -totals[n], n.casefold()),
            "Highest top-3 rate": lambda n: (-sum(counts[n].get(p, 0) for p in (1, 2, 3)) / totals[n], -totals[n], n.casefold())}
    shown = sorted(eligible, key=keys[order])[:limit]
    if not shown:
        st.info(f"No {noun} has {minimum} or more finished races under these conditions.")
        return
    places = sorted({p for n in shown for p in counts[n]})
    left, right, top, row_height, bar_height = 150, 90, 44, 34, 24
    width = 960
    height = top + row_height * len(shown) + 28
    plot = width - left - right
    scale = plot / max(totals[n] for n in shown) if not percent else None
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="{noun.title()} place counts"><rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
             'fill="#f8fafc" stroke="#cbd5e1"/>']
    x = left
    for place in places:
        label = _jp_ordinal(place)
        parts.append(f'<rect x="{x}" y="12" width="12" height="12" rx="2" fill="{_jp_colour(place)}"/>'
                     f'<text x="{x + 16}" y="22" font-size="11" fill="#0f172a">{label}</text>')
        x += 16 + 7 * len(label) + 14
    for row, name_value in enumerate(shown):
        y = top + row * row_height
        total = totals[name_value]
        short = name_value if len(name_value) <= 19 else name_value[:18] + "…"
        parts.append(f'<text x="{left - 8}" y="{y + bar_height / 2 + 4}" text-anchor="end" font-size="12" fill="#0f172a">'
                     f'<title>{escape(name_value)}</title>{escape(short)}</text>')
        cursor = left
        for place in places:
            count = counts[name_value].get(place, 0)
            if not count:
                continue
            seg = plot * count / total if percent else count * scale
            share = count / total
            info = _jp_attr([(noun.title(), name_value), ("Place", _jp_ordinal(place)), ("Count", f"{count} of {total} races"),
                              (f"Share of this {noun}'s races", f"{share:.1%}")]
                             + _jp_stats(members[(name_value, place)]))
            parts.append(f'<rect class="cell" x="{cursor:.1f}" y="{y}" width="{max(seg, 0.5):.1f}" height="{bar_height}" '
                         f'fill="{_jp_colour(place)}" stroke="#ffffff" stroke-width="1" data-info="{info}">'
                         f'<title>{escape(name_value)}: {_jp_ordinal(place)} place x {count}</title></rect>')
            if seg >= 20:
                parts.append(f'<text x="{cursor + seg / 2:.1f}" y="{y + bar_height / 2 + 4}" text-anchor="middle" font-size="11" '
                             f'fill="#ffffff" pointer-events="none">{count}</text>')
            cursor += seg
        parts.append(f'<text x="{width - right + 8}" y="{y + bar_height / 2 + 4}" font-size="11" fill="#475569">{total} races</text>')
    parts.append("</svg>")
    page = _hmt_page("".join(parts)).replace("</style>", ".cell.sel{stroke:#f59e0b;stroke-width:3px}</style>", 1)
    notes = []
    if len(eligible) > len(shown):
        notes.append(f"{len(eligible) - len(shown)} more {plural} not shown (limit {limit}).")
    if skipped:
        notes.append(f"{skipped} record(s) without a {noun} or a finished place number are not counted.")
    st.caption(f"{scope}: one bar per {noun}, one colored segment per finishing place (every place is shown separately, nothing is "
               "grouped). " + (f"Bars are scaled to each {noun}'s own races. " if percent else "Bar length is the number of races. ")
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
    for name in ("render_checklist_review_page", "main", "_hmt_page", "_jp_render", "_jp_stats", "_cv_reset_review_view"):
        if name not in functions:
            raise ValueError(f"{name} was not found. Install the jockey place chart scripts and the clear-checkbox scripts first.")
    if "_pc_render" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    anchors = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
               and isinstance(n.value.func, ast.Name) and n.value.func.id == "_jp_render"]
    if len(anchors) != 1:
        raise ValueError("The jockey place chart call was not recognized.")
    anchor = anchors[0]
    calls = ['_pc_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled, "trainer")',
             '_pc_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled, "stallion")']
    edits = []
    eol = text.eol(anchor.end_lineno)
    prefix = "" if text.lines[anchor.end_lineno - 1].endswith(("\n", "\r")) else eol
    position = text.line_end(anchor)
    indent = text.indent(anchor.lineno)
    edits.append((position, position, prefix + "".join(indent + call + eol for call in calls)))
    items = containing_list(parents[anchor], anchor)
    for offset, call in enumerate(calls, 1):
        items.insert(items.index(anchor) + offset, ast.parse(call).body[0])

    main = functions["main"]
    edits.append((text.starts[main.lineno - 1], text.starts[main.lineno - 1], text.out(PC_FN.strip() + "\n\n\n")))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(PC_FN).body

    reset = functions["_cv_reset_review_view"]
    segment = "".join(text.lines[reset.lineno - 1:reset.end_lineno])
    changed = segment
    for old, new in (
        ('"review_jockey_place_chart_",', '"review_jockey_place_chart_", "review_trainer_place_chart_", "review_stallion_place_chart_",'),
        ('"review_jockey_place_chart_limit_": 15,',
         '"review_jockey_place_chart_limit_": 15, "review_trainer_place_chart_minimum_": 3, "review_trainer_place_chart_limit_": 15, '
         '"review_stallion_place_chart_minimum_": 3, "review_stallion_place_chart_limit_": 15,'),
    ):
        if changed.count(old) != 1:
            raise ValueError("Clear All Filters code was not recognized. Install scripts/fix-clear-checkboxes.py and the jockey place chart first.")
        changed = changed.replace(old, new, 1)
    edits.append((text.starts[reset.lineno - 1], text.starts[reset.lineno - 1] + len(segment), changed))
    tree.body[tree.body.index(reset)] = ast.parse(changed.replace("\r\n", "\n")).body[0]

    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<trainer-and-stallion-place-count-stacked-bar-chart>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the trainer and stallion place chart update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add optional trainer and stallion place count stacked bar charts.")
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
        print("The trainer and stallion place charts are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-trainer-stallion-place-chart-{stamp}.bak")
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
