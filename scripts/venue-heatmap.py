#!/usr/bin/env python3
# scripts/venue-heatmap.py
#
# Requires scripts/make-change-20261214.py.
# Checklist Review: optional "Show top-three venue heatmap" checkbox directly below the distance and odds heatmaps
# (and above "Show prize over time"). Per venue: finished races, 1st/2nd/3rd counts, top-three count, win rate and
# top-three rate, sorted by top-three rate, with a minimum-races control (default 3) to hide tiny samples.
#
# Stop Streamlit before running: python scripts/venue-heatmap.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
VENUE_FN = r'''# TOP3_VENUE_HEATMAP_V1
def _hm_venue_heat(value, peak):
    alpha = 0.04 + 0.86 * (value / peak if peak else 0.0) if value else 0.04
    return f"rgba(59,130,246,{alpha:.2f})"


def _hm_venue(owner_id, first, second=None, second_enabled=False):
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
    head = "".join(f'<th style="padding:6px 8px;text-align:center;white-space:nowrap">{label}</th>'
                   for label in ("Races", "1st", "2nd", "3rd", "Top 3", "Win rate", "Top-3 rate"))
    body = []
    for name, (runs, one, two, three) in ordered:
        top3 = one + two + three
        cells = [(runs, str(runs), peaks["runs"]), (one, str(one), peaks["count"]), (two, str(two), peaks["count"]),
                 (three, str(three), peaks["count"]), (top3, str(top3), peaks["top3"]),
                 (one / runs, f"{one / runs:.0%}", 1.0), (top3 / runs, f"{top3 / runs:.0%}", 1.0)]
        tds = "".join(f'<td style="background:{_hm_venue_heat(value, peak)};color:#f8fafc;text-align:center;padding:9px 8px;'
                      f'border:1px solid #1e293b;min-width:52px">{escape(text)}</td>' for value, text, peak in cells)
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">{escape(name)}</th>{tds}</tr>')
    st.markdown("**Top-three finishes by venue**")
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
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
    if "_hm_render" not in functions or "render_checklist_review_page" not in functions or "main" not in functions:
        raise ValueError("Run scripts/make-change-20261214.py first.")
    if "_hm_venue" in functions:
        return source_text, False
    review = functions["render_checklist_review_page"]
    calls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_hm_render"]
    if len(calls) != 1:
        raise ValueError("The heatmap call in Checklist Review was not recognized.")
    anchor = calls[0]
    owner = next((n for n in ast.walk(review) if isinstance(n, ast.Name) and n.id == "owner_id"), None)
    if owner is None:
        raise ValueError("The review page does not expose owner_id.")
    text = "_hm_venue(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    container = next(getattr(parents[anchor], f) for f in ("body", "orelse", "finalbody")
                     if isinstance(getattr(parents[anchor], f, None), list) and any(i is anchor for i in getattr(parents[anchor], f)))
    container.insert(container.index(anchor) + 1, ast.parse(text).body[0])
    main = functions["main"]
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(VENUE_FN).body
    edits = [source.insert_after(anchor, text), (source.starts[main.lineno - 1], source.starts[main.lineno - 1], source.block(VENUE_FN))]
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<venue-heatmap>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the venue heatmap update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add an optional top-three venue heatmap to Checklist Review.")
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
        print("The venue heatmap is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-venue-heatmap-{stamp}.bak")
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
