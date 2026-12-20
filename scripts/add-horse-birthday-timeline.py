#!/usr/bin/env python3
# scripts/add-horse-birthday-timeline.py   (updated: rollback + per-race tap details)
#
# INSTALL / UPGRADE:   python scripts/add-horse-birthday-timeline.py app.py
# ROLLBACK (remove the feature, keep all other changes):
#                      python scripts/add-horse-birthday-timeline.py --rollback app.py
# RESTORE OLD BACKUP (replace app.py with the backup made before this feature was first installed;
#                      this also discards every later change to app.py):
#                      python scripts/add-horse-birthday-timeline.py --restore-backup app.py
#
# Requires scripts/updates-202612151000.py and scripts/update-timeline-for-ipad.py (venue timeline + tap popups)
# and the horse birthday feature already in app.py.
# Checklist Review: optional "Show horse birthday timeline by jockey" checkbox directly below
# "Show condition timeline by venue". Y axis = jockeys, X axis = Jan 1 to Dec 31 with the YEAR IGNORED.
# One dot per race at the horse's birth month/day. Tap or click a dot: horse, race date, place, prize (if any),
# venue, distance, birthday, days from birthday to race date, jockey. Running this again on an older install
# upgrades it in place. Stop Streamlit before running. Every run makes a verified timestamped app.py backup.
HB_FN = r'''# HORSE_BIRTHDAY_TIMELINE_V2
def _hb_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show horse birthday timeline by jockey", value=False, key=f"review_horse_birthday_timeline_visible_{owner_id}"):
        return
    from datetime import date
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the horse birthday timeline", value=False,
                                 key=f"review_horse_birthday_timeline_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum_col, limit_col = st.columns(2)
    with minimum_col:
        minimum = int(st.number_input("Minimum horses per jockey", min_value=1, max_value=1000, value=2, step=1,
                                      key=f"review_horse_birthday_timeline_minimum_{owner_id}"))
    with limit_col:
        limit = int(st.number_input("Maximum jockeys shown", min_value=1, max_value=100, value=20, step=1,
                                    key=f"review_horse_birthday_timeline_limit_{owner_id}"))
    birthdays = _bd_birthday_map_cached(owner_id)
    races, no_birthday, skipped = {}, set(), 0
    for entry in records:
        jockey = str(entry.get("jockey_name") or "").strip()
        horse_id = entry.get("horse_id")
        race_day = _ct_date(entry.get("date_of_race"))
        if not jockey or horse_id is None or race_day is None:
            skipped += 1
            continue
        birthday = birthdays.get(horse_id)
        if birthday is None:
            no_birthday.add(horse_id)
            continue
        races.setdefault(jockey, {}).setdefault(horse_id, []).append((race_day, birthday, entry))
    scope = "Second filter" if use_second else "First filter"
    eligible = [j for j, horses in races.items() if len(horses) >= minimum]
    jockeys = sorted(eligible, key=lambda j: (-len(races[j]), j.casefold()))[:limit]
    if not jockeys:
        st.info(f"No jockey has {minimum} or more horses with a registered birthday under these conditions.")
        return
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    base = date(2000, 1, 1)
    left, right, top, bottom = 130, 170, 14, 34
    width = 960
    plot = width - left - right

    def x_of(day):
        return left + plot * (date(2000, day.month, day.day) - base).days / 365

    groups, heights = {}, []
    for jockey in jockeys:
        stacks = {}
        for horse_id, items in races[jockey].items():
            birthday = items[0][1]
            stacks.setdefault((birthday.month, birthday.day), []).extend(
                (horse_id, race_day, birthday, entry) for race_day, birthday, entry in sorted(items, key=lambda item: item[0]))
        groups[jockey] = stacks
        heights.append(max(44, 14 + 9 * max((len(v) for v in stacks.values()), default=1)))
    height = top + bottom + sum(heights)
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="Horse birthdays by jockey, ignoring year">']
    for index, month in enumerate(months):
        start = (date(2000, index + 1, 1) - base).days
        end = (date(2000, index + 2, 1) - base).days if index < 11 else 366
        x1, x2 = left + plot * start / 365, left + plot * end / 365
        if index % 2 == 0:
            parts.append(f'<rect x="{x1:.1f}" y="{top}" width="{x2 - x1:.1f}" height="{height - top - bottom + 6}" fill="#1e293b" opacity="0.55"/>')
        parts.append(f'<text x="{(x1 + x2) / 2:.1f}" y="{height - 10}" text-anchor="middle" fill="#cbd5e1" font-size="11">{month}</text>')
    offset = top
    for row, jockey in enumerate(jockeys):
        band = heights[row]
        y_mid = offset + band / 2
        horses = races[jockey]
        counts = {}
        for items in horses.values():
            month = items[0][1].month
            counts[month] = counts.get(month, 0) + 1
        peak_month = min(counts, key=lambda m: (-counts[m], m))
        peak = f"{months[peak_month - 1]}: {counts[peak_month]}/{len(horses)} horses"
        name = jockey if len(jockey) <= 17 else jockey[:16] + "…"
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y_mid:.1f}" y2="{y_mid:.1f}" stroke="#334155" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y_mid + 4:.1f}" text-anchor="end" fill="#f8fafc" font-size="12"><title>{escape(jockey)}</title>{escape(name)}</text>')
        parts.append(f'<text x="{width - right + 10}" y="{y_mid + 4:.1f}" fill="#cbd5e1" font-size="11">{escape(peak)}</text>')
        for (month, day_of_month), stack in groups[jockey].items():
            count = len(stack)
            step = min(9, (band - 14) / max(count, 1))
            for index, (horse_id, race_day, birthday, entry) in enumerate(stack):
                x = x_of(birthday)
                y = y_mid + (index - (count - 1) / 2) * step
                place_text = str(entry.get("finished_place") or "").strip()
                place = int(place_text) if place_text.isdecimal() else None
                colour = "#34d399" if place is not None and place <= 3 else ("#94a3b8" if place is not None else "none")
                stroke = "#f8fafc" if place is None else "#0f172a"
                horse = str(entry.get("horse_name") or "").strip() or f"Horse #{horse_id}"
                prize = entry.get("prize")
                distance = entry.get("distance")
                days = (race_day - birthday).days
                pairs = [
                    ("Horse", horse), ("Race date", race_day.isoformat()),
                    ("Place", place_text if place_text else "No finished place recorded"),
                    ("Prize", f"¥{prize:,.0f}" if isinstance(prize, (int, float)) and not isinstance(prize, bool) and prize > 0 else ""),
                    ("Venue", str(entry.get("venue_name") or "").strip()),
                    ("Distance", f"{int(distance)} m" if isinstance(distance, (int, float)) and distance > 0 else ""),
                    ("Birthday", birthday.isoformat()),
                    ("Days from birthday", f"{days:,} days ({days / 365.25:.1f} years)"),
                    ("Jockey", jockey),
                ]
                label = f"{horse} | {race_day.isoformat()} | place {place_text or '-'} | born {birthday.isoformat()}"
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{colour}" stroke="{stroke}" stroke-width="1.2"><title>{escape(label)}</title></circle>')
                parts.append(f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="transparent" data-info="{_ct_info_attr(pairs)}"></circle>')
        offset += band
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span>'
              '<span>One dot per race, placed by the horse&#39;s birth month and day (year ignored). Tap a dot for details.</span></div>')
    html = _ct_touch_page("Horse birthdays by jockey (month and day only)", legend, "".join(parts))
    notes = []
    if len(eligible) > len(jockeys):
        notes.append(f"{len(eligible) - len(jockeys)} more jockey(s) not shown (limit {limit}).")
    if no_birthday:
        notes.append(f"{len(no_birthday)} horse(s) without a registered birthday are not drawn.")
    if skipped:
        notes.append(f"{skipped} record(s) without a jockey, horse or race date are skipped.")
    st.caption(f"{scope}: rows are jockeys; each dot is one race, placed by the horse's birth month and day (year ignored), so a "
               "jockey whose horses share a birth season shows a cluster. Dots of the same horse stack vertically. " + " ".join(notes))
    components.html(html, height=int(max(height + 90, 300)), scrolling=False)
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

MARKER = "# HORSE_BIRTHDAY_TIMELINE_V"
CALL = "_hb_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
PREFIX_OLD = '"review_jockey_venue_", "review_results_table_",'
PREFIX_NEW = '"review_jockey_venue_", "review_results_table_", "review_horse_birthday_timeline_",'
DEFAULT_OLD = '"review_jockey_venue_jockey_limit_": 20,'
DEFAULT_NEW = ('"review_jockey_venue_jockey_limit_": 20,'
               ' "review_horse_birthday_timeline_minimum_": 2, "review_horse_birthday_timeline_limit_": 20,')
BACKUP_GLOB = "{name}.before-horse-birthday-timeline-*.bak"


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def start(self, lineno):
        return self.starts[lineno - 1]

    def end(self, lineno):
        return self.starts[lineno - 1] + len(self.lines[lineno - 1])

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def block(self, text, gap):
        return text.strip().replace("\n", self.newline) + self.newline * gap


def containing_list(parent, statement):
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def top_functions(tree):
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def check_tree(updated, expected_tree, label):
    compile(updated, label, "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(expected_tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the horse birthday timeline.")


def review_anchor(review, name):
    found = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == name]
    return found


def function_start_line(source, node):
    line = node.lineno
    if line > 1 and source.lines[line - 2].strip().startswith(MARKER):
        line -= 1
    return line


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = top_functions(tree)
    for name in ("render_checklist_review_page", "main", "_ct_render_venue", "_ct_touch_page", "_ct_info_attr",
                 "_ct_date", "_bd_birthday_map_cached"):
        if name not in functions:
            raise ValueError("Run scripts/updates-202612151000.py, scripts/update-timeline-for-ipad.py and the horse "
                             f"birthday scripts first ({name} was not found).")
    existing = functions.get("_hb_render")
    if existing is not None:
        old_text = "".join(source.lines[function_start_line(source, existing) - 1:existing.end_lineno])
        if MARKER + "2" in old_text:
            return source_text, False
        start, end = source.start(function_start_line(source, existing)), source.end(existing.end_lineno)
        updated = source_text[:start] + source.block(HB_FN, 0) + source_text[end:]
        tree.body[tree.body.index(existing):tree.body.index(existing) + 1] = ast.parse(HB_FN).body
        check_tree(updated, tree, "<horse-birthday-timeline-upgrade>")
        return updated, True

    review = functions["render_checklist_review_page"]
    parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
    anchors = review_anchor(review, "_ct_render_venue")
    if len(anchors) != 1:
        raise ValueError("The venue timeline call in Checklist Review was not recognized.")
    anchor = anchors[0]
    edits = []
    eol = source.eol(anchor.end_lineno)
    prefix = "" if source.lines[anchor.end_lineno - 1].endswith(("\n", "\r")) else eol
    position = source.end(anchor.end_lineno)
    edits.append((position, position, prefix + source.indent(anchor.lineno) + CALL + eol))
    items = containing_list(parents[anchor], anchor)
    items.insert(items.index(anchor) + 1, ast.parse(CALL).body[0])

    main = functions["main"]
    edits.append((source.start(main.lineno), source.start(main.lineno), source.block(HB_FN, 3)))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(HB_FN).body

    reset = functions.get("_cv_reset_review_view")
    if reset is not None:
        segment = "".join(source.lines[reset.lineno - 1:reset.end_lineno])
        changed = segment.replace(PREFIX_OLD, PREFIX_NEW, 1).replace(DEFAULT_OLD, DEFAULT_NEW, 1)
        if changed != segment:
            edits.append((source.start(reset.lineno), source.end(reset.end_lineno), changed))
            tree.body[tree.body.index(reset)] = ast.parse(changed).body[0]

    updated = source_text
    for start, end, text in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + text + updated[end:]
    check_tree(updated, tree, "<horse-birthday-timeline>")
    return updated, True


def unpatch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = top_functions(tree)
    node = functions.get("_hb_render")
    review = functions.get("render_checklist_review_page")
    if node is None and (review is None or not review_anchor(review, "_hb_render")):
        return source_text, False
    edits = []
    if review is not None:
        parents = {c: p for p in ast.walk(review) for c in ast.iter_child_nodes(p)}
        for call in review_anchor(review, "_hb_render"):
            containing_list(parents[call], call).remove(call)
            edits.append((source.start(call.lineno), source.end(call.end_lineno), ""))
    if node is not None:
        first_line = function_start_line(source, node)
        last_line = node.end_lineno
        while last_line < len(source.lines) and source.lines[last_line].strip() == "" and last_line - node.end_lineno < 2:
            last_line += 1
        edits.append((source.start(first_line), source.end(last_line), ""))
        tree.body.remove(node)
    reset = functions.get("_cv_reset_review_view")
    if reset is not None:
        segment = "".join(source.lines[reset.lineno - 1:reset.end_lineno])
        changed = segment.replace(PREFIX_NEW, PREFIX_OLD, 1).replace(DEFAULT_NEW, DEFAULT_OLD, 1)
        if changed != segment:
            edits.append((source.start(reset.lineno), source.end(reset.end_lineno), changed))
            tree.body[tree.body.index(reset)] = ast.parse(changed).body[0]
    updated = source_text
    for start, end, text in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + text + updated[end:]
    check_tree(updated, tree, "<horse-birthday-timeline-rollback>")
    if "_hb_render" in updated:
        raise ValueError("A reference to the horse birthday timeline remains. Nothing was changed.")
    return updated, True


def write_verified(app, original, updated_text, tag):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.{tag}-{stamp}.bak")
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
            handle.write(updated_text)
        shutil.copymode(app, temporary)
        if app.read_bytes() != original:
            raise RuntimeError("Application changed before replacement. Retry.")
        temporary.replace(app)
        temporary = None
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return backup


def main():
    parser = argparse.ArgumentParser(description="Install, upgrade or roll back the horse birthday timeline.")
    parser.add_argument("app_file", nargs="?", default="app.py")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--rollback", action="store_true",
                      help="Remove the horse birthday timeline from app.py and keep every other change.")
    mode.add_argument("--restore-backup", action="store_true",
                      help="Replace app.py with the newest backup made before this feature was first installed "
                           "(also discards every later change to app.py).")
    arguments = parser.parse_args()
    app = Path(arguments.app_file).resolve()
    if not app.is_file():
        raise SystemExit(f"Application file not found: {app}")
    original = app.read_bytes()

    if arguments.restore_backup:
        backups = sorted(app.parent.glob(BACKUP_GLOB.format(name=app.name)))
        if not backups:
            raise SystemExit("No backup from this feature was found next to app.py. Nothing was changed.")
        chosen = backups[0]
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        safety = app.with_name(f"{app.name}.before-restore-{stamp}.bak")
        shutil.copy2(app, safety)
        if safety.read_bytes() != original:
            raise SystemExit("Safety backup verification failed. Nothing was changed.")
        temporary = app.with_name(f".{app.name}.restore.tmp")
        try:
            shutil.copyfile(chosen, temporary)
            shutil.copymode(app, temporary)
            temporary.replace(app)
        finally:
            if temporary.exists():
                temporary.unlink()
        print(f"Restored {chosen.name} over {app.name}.")
        print(f"Your previous app.py was saved as: {safety}")
        print("Every change made to app.py after that backup is gone. Restart Streamlit to apply the change.")
        return

    try:
        if arguments.rollback:
            updated, changed = unpatch_source(original.decode("utf-8-sig"))
        else:
            updated, changed = patch_source(original.decode("utf-8-sig"))
    except Exception as error:
        raise SystemExit(f"Validation failed. Application was not changed.\n{error}") from error
    if not changed:
        print("The horse birthday timeline is not installed." if arguments.rollback
              else "The horse birthday timeline is already installed (latest version).")
        return
    if arguments.rollback:
        tag = "before-horse-birthday-rollback"
    elif b"_hb_render" in original:
        tag = "before-horse-birthday-upgrade"
    else:
        tag = "before-horse-birthday-timeline"
    backup = write_verified(app, original, updated, tag)
    print(f"Updated application: {app}")
    print(f"Source backup: {backup}")
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
