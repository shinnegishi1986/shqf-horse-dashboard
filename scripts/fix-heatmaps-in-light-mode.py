#!/usr/bin/env python3
# scripts/fix-heatmaps-in-light-mode.py
#
# Checklist Review: the top-three distance, odds and venue heatmaps used white text and faint grey labels,
# which disappear on a white (light mode) page. The tables now use their own opaque colors: light header/label/total
# cells with dark text, blue heat cells whose text color is chosen automatically for contrast, and light borders.
# They look the same in light and dark mode (a light table card on a dark page).
# The bracket/horse number matrix, jockey/venue matrix and timelines already have their own dark chart frame.
#
# Stop Streamlit before running: python scripts/fix-heatmaps-in-light-mode.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
HELPER = r'''# HEATMAP_LIGHT_MODE_V1
def _hm_cell_style(alpha):
    def mix(channel):
        return round(255 + (channel - 255) * alpha)

    red, green, blue = mix(59), mix(130), mix(246)

    def linear(value):
        value = value / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    luminance = 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)
    white_contrast = 1.05 / (luminance + 0.05)
    dark_contrast = (luminance + 0.05) / (0.009 + 0.05)
    colour = "#ffffff" if white_contrast > dark_contrast else "#0f172a"
    return f"background:rgb({red},{green},{blue});color:{colour}"
'''
NEW_DRAW = r'''def _hm_draw(title, rows, order, axis_title):
    from html import escape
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
            tip = escape(f"{place} | {label}: {count} record(s), {row['Share']:.1%} of top 3")
            tds.append(f'<td title="{tip}" style="{_hm_cell_style(alpha)};text-align:center;'
                       f'padding:10px 8px;border:1px solid #cbd5e1;min-width:44px">{count if count else ""}</td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{place}</th>{"".join(tds)}</tr>')
    totals = []
    for label in order:
        count = sum(cells.get((place, label), {"Records": 0})["Records"] for place in places)
        totals.append(f'<td style="text-align:center;padding:6px 8px;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;border-top:2px solid #64748b">{count if count else ""}</td>')
    body.append(f'<tr><th style="padding:6px 10px;text-align:left;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;border-top:2px solid #64748b">Top 3</th>{"".join(totals)}</tr>')
    st.markdown(f"**{escape(title)}**")
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#0f172a">'
        f'<thead><tr><th style="background:#f1f5f9;border:1px solid #cbd5e1"></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
        unsafe_allow_html=True,
    )'''
NEW_HEAT = r'''def _hm_venue_heat(value, peak):
    alpha = 0.04 + 0.86 * (value / peak if peak else 0.0) if value else 0.04
    return _hm_cell_style(alpha)
'''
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
    stats = {}
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        if not place.isdecimal():
            continue
        name = str(entry.get("venue_name") or "").strip() or "No venue selected"
        row = stats.setdefault(name, [0, 0, 0, 0])
        row[0] += 1
        if place in ("1", "2", "3"):
            row[int(place)] += 1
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
        tds = "".join(f'<td style="{_hm_venue_heat(value, peak)};text-align:center;padding:9px 8px;'
                      f'border:1px solid #cbd5e1;min-width:52px">{escape(text)}</td>' for value, text, peak in cells)
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{escape(name)}</th>{tds}</tr>')
    st.markdown("**Top-three finishes by venue**")
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#0f172a">'
        f'<thead><tr><th style="background:#f1f5f9;border:1px solid #cbd5e1"></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
        unsafe_allow_html=True,
    )'''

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
    if "_hm_draw" not in functions:
        raise ValueError("The distance/odds heatmap code (_hm_draw) was not found. Install the heatmap scripts first.")
    if "_hm_cell_style" in functions:
        return source_text, False
    replacements = {"_hm_draw": NEW_DRAW}
    if "_hm_venue_heat" in functions and "_hm_venue" in functions:
        replacements["_hm_venue_heat"] = NEW_HEAT
        replacements["_hm_venue"] = NEW_VENUE
    elif "_hm_venue_heat" in functions or "_hm_venue" in functions:
        raise ValueError("The venue heatmap code was not recognized.")
    edits = []
    draw = functions["_hm_draw"]
    edits.append((source.line_start(draw), source.line_start(draw), source.text_of(HELPER, 2)))
    tree.body[tree.body.index(draw):tree.body.index(draw)] = ast.parse(HELPER).body
    for name, text in replacements.items():
        old = functions[name]
        segment = ast.get_source_segment(source_text, old)
        if "#f8fafc" not in segment and "rgba(59,130,246" not in segment:
            raise ValueError(f"{name} was not recognized (it was already changed).")
        edits.append((source.line_start(old), source.line_end(old), source.text_of(text, 0)))
        tree.body[tree.body.index(old):tree.body.index(old) + 1] = ast.parse(text).body
    updated = source_text
    for start, end, text in sorted(edits, key=lambda item: (item[0], item[1]), reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<fix-heatmaps-in-light-mode>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the heatmap functions.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Make the distance, odds and venue heatmaps readable in light mode.")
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
        print("The light mode heatmap fix is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-heatmap-light-mode-{stamp}.bak")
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
