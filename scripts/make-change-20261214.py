#!/usr/bin/env python3
# scripts/make-change-20261214.py
#
# Requires the earlier birthday/search scripts (add-birthday, fix-birthday-and-search-criteria,
# fix-inputs20261212, make-changes-202612122200).
#   1. Checklist Review: "Use From value as To value" for Distance and Previous Distance (first and second filter),
#      side by side with the Apply filter checkbox. Clear All Filters clears them too.
#   2. Previous Weight: new field in Race Checklist and the checklist editor, stored in checklists.previous_horse_weight.
#      Race Checklist fills the third value live from any two of Horse Weight / Previous Weight / Weight Change;
#      the editor (a form) fills it when Update Checklist is pressed.
#   3. Checklist Review: Previous Weight filter (enable + From-as-To side by side) in the left filter column.
#   4. Checklist Review: optional top-three distance heatmap and odds heatmap above "Show prize over time".
#
# Stop Streamlit before running: python scripts/make-change-20261214.py app.py
# Creates a verified timestamped app.py backup. One nullable column is added to checklists at start; no records change.
PW_HELPERS = r'''# PREVIOUS_WEIGHT_V1
def _pw_ensure_column():
    if st.session_state.get("_pw_column_ready"):
        return
    from contextlib import closing
    with closing(get_db_connection()) as conn, conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(checklists)").fetchall()}
        if "previous_horse_weight" not in columns:
            conn.execute("ALTER TABLE checklists ADD COLUMN previous_horse_weight REAL")
    st.session_state["_pw_column_ready"] = True


def _pw_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number == number else 0.0


def _pw_link(weight_key, previous_key, change_key, source):
    weight = _pw_number(st.session_state.get(weight_key))
    previous = _pw_number(st.session_state.get(previous_key))
    change = _pw_number(st.session_state.get(change_key))
    if source == "weight":
        if weight > 0 and previous > 0:
            change = weight - previous
        elif weight > 0 and change != 0 and weight - change > 0:
            previous = weight - change
    elif source == "previous":
        if previous > 0 and weight > 0:
            change = weight - previous
        elif previous > 0 and change != 0 and previous + change > 0:
            weight = previous + change
    else:
        if weight > 0 and weight - change > 0:
            previous = weight - change
        elif previous > 0 and previous + change > 0:
            weight = previous + change
    limit = lambda value, low, high: min(high, max(low, round(value, 1)))
    st.session_state[weight_key] = limit(weight, 0.0, 999.9)
    st.session_state[previous_key] = limit(previous, 0.0, 999.9)
    st.session_state[change_key] = limit(change, -999.9, 999.9)


def _pw_resolve(weight, previous, change):
    weight, previous, change = _pw_number(weight), _pw_number(previous), _pw_number(change)
    if weight > 0 and previous > 0:
        change = round(weight - previous, 1)
    elif weight > 0 and change != 0 and weight - change > 0:
        previous = round(weight - change, 1)
    return previous, change


def _pw_race_previous_input(registration_key):
    value = st.number_input(
        "Previous Weight (kg) (optional)", min_value=0.0, max_value=999.9, value=0.0, step=0.1,
        key=registration_key("previous_horse_weight"), on_change=_pw_link,
        args=(registration_key("horse_weight"), registration_key("previous_horse_weight"),
              registration_key("weight_change"), "previous"),
        help="Weight at the previous race. With Horse Weight it calculates Weight Change; with Weight Change and Horse Weight it is filled automatically.",
    )
    st.session_state["_pw_pending"] = {"owner": st.session_state.get("user_id"), "value": value}
    return value


def _pw_after_add(owner_id, horse_id, race_date, value):
    from contextlib import closing
    if not value or value <= 0 or not race_date:
        return
    _pw_ensure_column()
    with closing(get_db_connection()) as conn, conn:
        row = conn.execute(
            "SELECT id FROM checklists WHERE owner_id = ? AND date_of_race = ? AND horse_id IS ? ORDER BY id DESC LIMIT 1",
            (owner_id, str(race_date), horse_id)).fetchone()
        if row is not None:
            conn.execute("UPDATE checklists SET previous_horse_weight = ? WHERE id = ? AND owner_id = ?",
                         (round(float(value), 1), row[0], owner_id))




def _pw_editor_keys(owner_id, entry_id):
    return {name: f"pw_edit_{owner_id}_{entry_id}_{name}" for name in ("weight", "previous", "change")}


def _pw_editor_previous_input(owner_id, entry):
    from contextlib import closing
    keys = _pw_editor_keys(owner_id, entry["id"])
    if keys["previous"] not in st.session_state:
        _pw_ensure_column()
        with closing(get_db_connection()) as conn:
            row = conn.execute("SELECT previous_horse_weight FROM checklists WHERE id = ? AND owner_id = ?",
                               (entry["id"], owner_id)).fetchone()
        st.session_state[keys["previous"]] = float(row[0]) if row and row[0] else None
    return st.number_input(
        "Previous Weight (kg) (optional)", min_value=0.0, max_value=999.9, value=None, step=0.1, key=keys["previous"],
        help="Press Update Checklist to calculate the missing one of Horse Weight, Previous Weight and Weight Change.")


def _pw_save(owner_id, entry_id, previous):
    from contextlib import closing
    try:
        _pw_ensure_column()
        value = round(_pw_number(previous), 1)
        with closing(get_db_connection()) as conn, conn:
            conn.execute("UPDATE checklists SET previous_horse_weight = ? WHERE id = ? AND owner_id = ?",
                         (value if value > 0 else None, entry_id, owner_id))
    except Exception as error:
        st.warning(f"The checklist was updated, but the previous weight could not be saved: {error}")
    for key in _pw_editor_keys(owner_id, entry_id).values():
        try:
            st.session_state.pop(key, None)
        except Exception:
            pass


def _pw_filter_state(owner_id):
    return {
        "enable": (f"pw_enable_{owner_id}", f"pw_stored_enable_{owner_id}"),
        "from": (f"pw_from_{owner_id}", f"pw_stored_from_{owner_id}"),
        "to": (f"pw_to_{owner_id}", f"pw_stored_to_{owner_id}"),
        "exact": (_bd_exact_key(owner_id, "previous_weight"), f"pw_stored_exact_{owner_id}"),
    }


def _pw_filter_values(owner_id):
    values = {}
    for name, (widget, stored) in _pw_filter_state(owner_id).items():
        values[name] = st.session_state[widget] if widget in st.session_state else st.session_state.get(stored)
    low, high = values["from"], values["to"]
    if values["exact"] and low is not None:
        high = low
    return bool(values["enable"]), low, high


def _pw_review_filter_controls(owner_id):
    state = _pw_filter_state(owner_id)
    for widget, stored in state.values():
        if widget not in st.session_state and st.session_state.get(stored) is not None:
            st.session_state[widget] = st.session_state[stored]
    with st.container(key="bd_side_previous_weight"):
        _bd_side_by_side_css()
        columns = st.columns(2)
        with columns[0]:
            enable = st.checkbox("Enable Previous Weight filter", key=state["enable"][0])
        with columns[1]:
            exact = _bd_exact_checkbox(owner_id, "previous_weight")
    low = st.number_input("From Previous Weight (kg)", min_value=0.0, max_value=999.9, value=None, step=0.1,
                          key=state["from"][0], disabled=not enable)
    high = st.number_input("To Previous Weight (kg)", min_value=0.0, max_value=999.9, value=None, step=0.1,
                           key=state["to"][0], disabled=(not enable) or exact)
    st.session_state[state["enable"][1]] = enable
    st.session_state[state["from"][1]] = low
    st.session_state[state["to"][1]] = high
    st.session_state[state["exact"][1]] = exact


def _pw_review_checklists(owner_id, checklists):
    from contextlib import closing
    enabled, low, high = _pw_filter_values(owner_id)
    if not enabled or (low is None and high is None):
        return checklists
    if low is not None and high is not None and low > high:
        st.warning("Previous Weight: From is greater than To, so no checklist can match.")
        return []
    _pw_ensure_column()
    with closing(get_db_connection()) as conn:
        weights = {row[0]: row[1] for row in conn.execute(
            "SELECT id, previous_horse_weight FROM checklists WHERE owner_id = ? AND previous_horse_weight IS NOT NULL",
            (owner_id,)).fetchall()}
    lower = -1.0 if low is None else round(float(low), 1) - 0.0001
    upper = 10 ** 6 if high is None else round(float(high), 1) + 0.0001
    get_weight = weights.get
    return [item for item in checklists if (value := get_weight(item.get("id"))) is not None and lower <= value <= upper]
'''
ADD_REPLACEMENT = r'''def _bd_add_checklist(function, *args, **kwargs):
    pending = st.session_state.get("_bd_pending") or {}
    owner_id = kwargs.get("owner_id", args[0] if args else None)
    horse_id = kwargs.get("horse_id", args[1] if len(args) > 1 else None)
    birthday = pending.get("birthday") if pending.get("owner") == owner_id else None
    race_date = pending.get("race_date")
    if birthday is not None and race_date is not None and birthday > race_date:
        return (False, "Horse birthday cannot be after the race date.")
    previous = st.session_state.get("_pw_pending") or {}
    previous_weight = previous.get("value") if previous.get("owner") == owner_id else None
    result = function(*args, **kwargs)
    saved = isinstance(result, (tuple, list)) and result and result[0] is True
    if birthday is not None and horse_id is not None and saved:
        try:
            _bd_set(owner_id, horse_id, birthday)
        except Exception as error:
            st.warning(f"The checklist was saved, but the horse birthday could not be saved: {error}")
    if saved and previous_weight:
        try:
            _pw_after_add(owner_id, horse_id, kwargs.get("date_of_race"), previous_weight)
        except Exception as error:
            st.warning(f"The checklist was saved, but the previous weight could not be saved: {error}")
    return result
'''
RESET_NEW = r'''def _bd_reset_search_options(owner_id, scope):
    names = [f"{scope}_{field}" for field in ("bracket", "horse", "weight", "weight_change", "distance", "previous_distance")]
    if scope == "first":
        names += ["birthday_days", "previous_weight"]
    for name in names:
        try:
            st.session_state[_bd_exact_key(owner_id, name)] = False
        except Exception:
            pass
    if scope == "first":
        for widget, stored in _bd_age_state(owner_id).values():
            st.session_state[stored] = None
            try:
                st.session_state[widget] = False if "exact" in widget else None
            except Exception:
                pass
        for name, (widget, stored) in _pw_filter_state(owner_id).items():
            st.session_state[stored] = None
            try:
                st.session_state[widget] = False if name in ("enable", "exact") else None
            except Exception:
                pass
        st.session_state.pop(f"bd_age_summary_{owner_id}", None)
'''
HEAT_FNS = r'''# TOP3_HEATMAPS_V1
_HM_ODDS_EDGES = ((0, "Under 2.0"), (2, "2.0-2.9"), (3, "3.0-3.9"), (4, "4.0-4.9"), (5, "5.0-6.9"),
                  (7, "7.0-9.9"), (10, "10-14.9"), (15, "15-19.9"), (20, "20-29.9"), (30, "30-49.9"), (50, "50+"))


def _hm_odds_bucket(value):
    label = _HM_ODDS_EDGES[0][1]
    for edge, name in _HM_ODDS_EDGES:
        if value >= edge:
            label = name
    return label


def _hm_distance_buckets(values):
    distinct = sorted(set(values))
    if len(distinct) <= 30:
        return {value: f"{value}m" for value in distinct}, [f"{value}m" for value in distinct]
    mapping = {value: f"{value // 200 * 200}-{value // 200 * 200 + 199}m" for value in distinct}
    order = sorted(set(mapping.values()), key=lambda label: int(label.split("-")[0]))
    return mapping, order


def _hm_draw(title, rows, order, axis_title):
    from html import escape
    cells = {(row["Place"], row[axis_title]): row for row in rows}
    peak = max([row["Records"] for row in rows] + [1])
    places = ("1st", "2nd", "3rd")
    head = "".join(f'<th style="padding:6px 8px;text-align:center;font-weight:600;white-space:nowrap">{escape(label)}</th>' for label in order)
    body = []
    for place in places:
        tds = []
        for label in order:
            row = cells.get((place, label), {"Records": 0, "Share": 0.0})
            count = row["Records"]
            alpha = 0.06 + 0.84 * count / peak if count else 0.04
            tip = escape(f"{place} | {label}: {count} record(s), {row['Share']:.1%} of top 3")
            tds.append(f'<td title="{tip}" style="background:rgba(59,130,246,{alpha:.2f});color:#f8fafc;text-align:center;'
                       f'padding:10px 8px;border:1px solid #1e293b;min-width:44px">{count if count else ""}</td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">{place}</th>{"".join(tds)}</tr>')
    totals = []
    for label in order:
        count = sum(cells.get((place, label), {"Records": 0})["Records"] for place in places)
        totals.append(f'<td style="text-align:center;padding:6px 8px;color:#cbd5e1;border-top:2px solid #334155">{count if count else ""}</td>')
    body.append(f'<tr><th style="padding:6px 10px;text-align:left;color:#cbd5e1;border-top:2px solid #334155">Top 3</th>{"".join(totals)}</tr>')
    st.markdown(f"**{escape(title)}**")
    st.markdown(
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
        unsafe_allow_html=True,
    )


def _hm_records(owner_id, kind, first, second, second_enabled):
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for this heatmap", value=False,
                                 key=f"review_heatmap_{kind}_second_{owner_id}")
    records = second if use_second and second is not None else first
    top3 = [e for e in records if str(e.get("finished_place") or "").strip() in ("1", "2", "3")]
    return top3, ("Second filter" if use_second else "First filter"), len(records)


def _hm_distance(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show top-three distance heatmap", value=False, key=f"review_heatmap_distance_visible_{owner_id}"):
        return
    top3, scope, total = _hm_records(owner_id, "distance", first, second, second_enabled)
    usable = [(e, e.get("distance")) for e in top3 if isinstance(e.get("distance"), (int, float)) and e.get("distance") > 0]
    if not usable:
        st.info("No first-, second- or third-place finishers with a distance match these conditions.")
        return
    mapping, order = _hm_distance_buckets([int(d) for _, d in usable])
    names = {"1": "1st", "2": "2nd", "3": "3rd"}
    counts = {(names[str(e["finished_place"]).strip()], mapping[int(d)]): 0 for e, d in usable}
    for e, d in usable:
        counts[(names[str(e["finished_place"]).strip()], mapping[int(d)])] += 1
    rows = [{"Place": place, "Distance": label, "Records": counts.get((place, label), 0),
             "Share": counts.get((place, label), 0) / len(usable),
             "Label": str(counts.get((place, label), 0)) if counts.get((place, label), 0) else ""}
            for place in ("1st", "2nd", "3rd") for label in order]
    totals = {}
    for (place, label), n in counts.items():
        totals[label] = totals.get(label, 0) + n
    best = max(totals, key=totals.get)
    st.caption(f"{scope}: {len(usable)} top-three finishes of {total} matching records. Most top-three finishes: {best} ({totals[best]}). "
               f"{len(top3) - len(usable)} top-three records without a distance are excluded. Each record is one checklist.")
    _hm_draw("Top-three finishes by distance", rows, order, "Distance")


def _hm_odds(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show top-three odds heatmap", value=False, key=f"review_heatmap_odds_visible_{owner_id}"):
        return
    top3, scope, total = _hm_records(owner_id, "odds", first, second, second_enabled)
    usable = [e for e in top3 if isinstance(e.get("odds"), (int, float)) and e.get("odds") > 0]
    if not usable:
        st.info("No first-, second- or third-place finishers with odds match these conditions.")
        return
    order = [name for _, name in _HM_ODDS_EDGES]
    names = {"1": "1st", "2": "2nd", "3": "3rd"}
    counts = {}
    for e in usable:
        key = (names[str(e["finished_place"]).strip()], _hm_odds_bucket(float(e["odds"])))
        counts[key] = counts.get(key, 0) + 1
    rows = [{"Place": place, "Odds": label, "Records": counts.get((place, label), 0),
             "Share": counts.get((place, label), 0) / len(usable),
             "Label": str(counts.get((place, label), 0)) if counts.get((place, label), 0) else ""}
            for place in ("1st", "2nd", "3rd") for label in order]
    totals = {}
    for (place, label), n in counts.items():
        totals[label] = totals.get(label, 0) + n
    best = max(totals, key=totals.get)
    st.caption(f"{scope}: {len(usable)} top-three finishes of {total} matching records. Most top-three finishes at odds {best} ({totals[best]}). "
               f"{len(top3) - len(usable)} top-three records without odds are excluded.")
    _hm_draw("Top-three finishes by odds", rows, order, "Odds")


def _hm_render(owner_id, first, second=None, second_enabled=False):
    _hm_distance(owner_id, first, second, second_enabled)
    _hm_odds(owner_id, first, second, second_enabled)
'''

import argparse
import ast
import re
import textwrap
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

PREREQUISITES = {"_bd_review_filter_controls", "_bd_review_checklists", "_bd_exact_checkbox", "_bd_exact_value",
                 "_bd_exact_checked", "_bd_exact_key", "_bd_age_state", "_bd_reset_search_options",
                 "_bd_add_checklist", "_bd_side_by_side_css", "render_checklist_review_page",
                 "render_race_checklist_page", "render_checklist_editor", "init_db"}
LABEL = re.compile(r"^(Second Filter )?(From|To) (Distance|Previous Distance) \(meters\)$")
NAMES = {"Distance": "distance", "Previous Distance": "previous_distance"}


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def offset(self, lineno, column):
        line = self.lines[lineno - 1]
        return self.starts[lineno - 1] + len(line.encode("utf-8")[:column].decode("utf-8"))

    def start(self, node):
        return self.offset(node.lineno, node.col_offset)

    def end(self, node):
        return self.offset(node.end_lineno, node.end_col_offset)

    def line_start(self, node):
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        return self.starts[first - 1]

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or self.newline

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def insert_after(self, statement, text):
        eol = self.eol(statement.end_lineno)
        prefix = "" if self.lines[statement.end_lineno - 1].endswith(("\n", "\r")) else eol
        position = self.line_end(statement)
        indent = self.indent(statement.lineno)
        return (position, position, prefix + "".join(indent + part + eol for part in text.splitlines()))

    def insert_before(self, statement, text):
        position = self.starts[statement.lineno - 1]
        eol = self.eol(statement.lineno)
        indent = self.indent(statement.lineno)
        return (position, position, "".join(indent + part + eol for part in text.splitlines()))

    def block(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 3

    def function_text(self, text):
        return text.strip().replace("\n", self.newline) + self.newline * 2


def top_functions(tree):
    return [n for n in tree.body if isinstance(n, ast.FunctionDef)]


def function_named(tree, name):
    found = [n for n in top_functions(tree) if n.name == name]
    if len(found) != 1:
        raise ValueError(f"Expected one {name}; found {len(found)}.")
    return found[0]


def parent_map(tree):
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


def body_list(parents, statement):
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def assigned(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]


def constants_in(call):
    values = [a.value for a in call.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    values += [k.value.value for k in call.keywords if isinstance(k.value, ast.Constant) and isinstance(k.value.value, str)]
    return values


def add_keywords(source, call, text):
    tail = max([*call.args, *call.keywords], key=lambda n: (n.end_lineno, n.end_col_offset))
    keywords = ast.parse(f"f({text.lstrip(', ')})", mode="eval").body.keywords
    return (source.end(tail), source.end(tail), ", " + text.lstrip(", ")), (lambda c=call, k=keywords: c.keywords.extend(k))


def is_checkbox(statement):
    value = getattr(statement, "value", None)
    return isinstance(statement, (ast.Assign, ast.Expr)) and isinstance(value, ast.Call) and ast.unparse(value.func) == "st.checkbox"


def plan_exact(source, tree, parents):
    edits, actions, notes, count = [], [], [], 0
    for function in top_functions(tree):
        if not any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(function)):
            continue
        found = {}
        for node in ast.walk(function):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call):
                for label in constants_in(node.value):
                    match = LABEL.match(label)
                    if match:
                        found.setdefault(("second" if match.group(1) else "first", NAMES[match.group(3)]), {}).setdefault(match.group(2), node)
        for (scope, field), pair in sorted(found.items()):
            if set(pair) != {"From", "To"} or pair["From"].lineno >= pair["To"].lineno:
                continue
            first, last = pair["From"], pair["To"]
            name = f"{scope}_{field}"
            from_name, to_name = first.targets[0].id, last.targets[0].id
            items = body_list(parents, first)
            index = items.index(first)
            enable = items[index - 1] if index else None
            newline = source.newline
            if enable is not None and is_checkbox(enable):
                indent = source.indent(enable.lineno)
                original = "".join(source.lines[enable.lineno - 1:enable.end_lineno])
                original = "".join((indent + "        " + line[len(indent):]) if line.strip() else line for line in original.splitlines(True))
                text = (
                    f"{indent}with st.container(key='bd_side_{name}'):{newline}"
                    f"{indent}    _bd_side_by_side_css(){newline}"
                    f"{indent}    _bd_columns_{name} = st.columns(2){newline}"
                    f"{indent}    with _bd_columns_{name}[0]:{newline}"
                    f"{original.rstrip(chr(13) + chr(10))}{newline}"
                    f"{indent}    with _bd_columns_{name}[1]:{newline}"
                    f"{indent}        _bd_exact_checkbox(owner_id, '{name}'){newline}"
                )
                edits.append((source.starts[enable.lineno - 1], source.line_end(enable), text))
                snippet = ast.parse(textwrap.dedent(text.replace("\r\n", "\n"))).body[0]
                actions.append(lambda b=items, e=enable, s=snippet: b.__setitem__(b.index(e), s))
            else:
                edits.append(source.insert_before(first, f"_bd_exact_checkbox(owner_id, '{name}')"))
                actions.append(lambda b=items, f=first, n=name: b.insert(b.index(f), ast.parse(f"_bd_exact_checkbox(owner_id, '{n}')").body[0]))
            after = f"{to_name} = _bd_exact_value(owner_id, '{name}', {from_name}, {to_name})"
            edits.append(source.insert_after(last, after))
            actions.append(lambda l=last, t=after: (lambda b: b.insert(b.index(l) + 1, ast.parse(t).body[0]))(body_list(parents, l)))
            checked = f"_bd_exact_checked(owner_id, '{name}')"
            call = last.value
            existing = [k for k in call.keywords if k.arg == "disabled"]
            if existing:
                value = existing[0].value
                edits.append((source.start(value), source.end(value), f"({source.text[source.start(value):source.end(value)]}) or {checked}"))
                actions.append(lambda k=existing[0], c=checked: setattr(k, "value", ast.BoolOp(op=ast.Or(), values=[k.value, ast.parse(c, mode="eval").body])))
            else:
                edit, action = add_keywords(source, call, f"disabled={checked}")
                edits.append(edit)
                actions.append(action)
            count += 1
    if count == 0:
        notes.append("The Distance and Previous Distance From/To filters were not recognized.")
    elif count < 4:
        notes.append(f"The From-as-To option was added to {count} of 4 distance filters.")
    return edits, actions, notes


def plan_race(source, tree, parents):
    race = function_named(tree, "render_race_checklist_page")
    weights = [n for n in assigned(race, "horse_weight") if isinstance(n.value, ast.Call)]
    changes = [n for n in assigned(race, "weight_change") if isinstance(n.value, ast.Call)]
    if len(weights) != 1 or len(changes) != 1:
        raise ValueError("The Race Checklist weight inputs were not recognized.")
    weight, change = weights[0], changes[0]
    edits, actions = [], []
    link = "on_change=_pw_link, args=(registration_key('horse_weight'), registration_key('previous_horse_weight'), registration_key('weight_change'), '{}')"
    for node, source_name in ((weight, "weight"), (change, "change")):
        edit, action = add_keywords(source, node.value, link.format(source_name))
        edits.append(edit)
        actions.append(action)
    field = "previous_horse_weight = _pw_race_previous_input(registration_key)"
    edits.append(source.insert_after(weight, field))
    actions.append(lambda w=weight: (lambda b: b.insert(b.index(w) + 1, ast.parse(field).body[0]))(body_list(parents, w)))
    return edits, actions


def plan_editor(source, tree, parents):
    editor = function_named(tree, "render_checklist_editor")
    weights, changes = assigned(editor, "edit_horse_weight"), assigned(editor, "edit_weight_change")
    snapshots = assigned(editor, "_review_update_filter_snapshot")
    updates = [n for n in ast.walk(editor) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
               and isinstance(n.value.func, ast.Name) and n.value.func.id == "update_checklist"]
    if len(weights) != 1 or len(changes) != 1 or len(snapshots) != 1 or len(updates) != 1:
        raise ValueError("The checklist editor weight inputs were not recognized.")
    weight, change, snapshot, update = weights[0], changes[0], snapshots[0], updates[0]
    siblings = body_list(parents, update)
    success = next((s for s in siblings[siblings.index(update) + 1:] if isinstance(s, ast.If) and isinstance(s.test, ast.Name) and s.test.id == "success"), None)
    if success is None:
        raise ValueError("The Update Checklist success branch was not found.")
    edits, actions = [], []
    for node, name in ((weight, "weight"), (change, "change")):
        edit, action = add_keywords(source, node.value, f"key=_pw_editor_keys(owner_id, entry['id'])['{name}']")
        edits.append(edit)
        actions.append(action)
    field = "edit_previous_weight = _pw_editor_previous_input(owner_id, entry)"
    edits.append(source.insert_after(weight, field))
    actions.append(lambda w=weight: (lambda b: b.insert(b.index(w) + 1, ast.parse(field).body[0]))(body_list(parents, w)))
    resolve = "edit_previous_weight, edit_weight_change = _pw_resolve(edit_horse_weight, edit_previous_weight, edit_weight_change)"
    edits.append(source.insert_before(snapshot, resolve))
    actions.append(lambda s=snapshot: (lambda b: b.insert(b.index(s), ast.parse(resolve).body[0]))(body_list(parents, s)))
    save = "_pw_save(owner_id, entry['id'], edit_previous_weight)"
    edits.append(source.insert_before(success.body[0], save))
    actions.append(lambda s=success: s.body.insert(0, ast.parse(save).body[0]))
    return edits, actions


def plan_review(source, tree, parents):
    review = function_named(tree, "render_checklist_review_page")
    calls = [n for n in ast.walk(review) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "_bd_review_checklists"]
    controls = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                and isinstance(n.value.func, ast.Name) and n.value.func.id == "_bd_review_filter_controls"]
    trends = [n for n in ast.walk(review) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
              and isinstance(n.value.func, ast.Name) and n.value.func.id == "_crp_render_trend"]
    if len(calls) != 1 or len(controls) != 1 or len(trends) != 1:
        raise ValueError("The Checklist Review page was not recognized.")
    withs = {w.items[0].context_expr.id: w for w in ast.walk(review)
             if isinstance(w, ast.With) and len(w.items) == 1 and isinstance(w.items[0].context_expr, ast.Name)}
    left = None
    for node in ast.walk(review):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "st.columns"
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple) and len(node.targets[0].elts) == 2
                and all(isinstance(e, ast.Name) for e in node.targets[0].elts)):
            first, second = (e.id for e in node.targets[0].elts)
            if first in withs and second in withs and any(n is controls[0] for n in ast.walk(withs[first])) or \
                    first in withs and second in withs and any(n is controls[0] for n in ast.walk(withs[second])):
                left = withs[first]
    if left is None:
        raise ValueError("The left filter column was not found.")
    call = calls[0].value
    edits = [(source.start(call), source.start(call), "_pw_review_checklists(owner_id, "), (source.end(call), source.end(call), ")")]
    original = call
    def wrap(a=calls[0]):
        a.value = ast.Call(func=ast.Name(id="_pw_review_checklists", ctx=ast.Load()),
                           args=[ast.Name(id="owner_id", ctx=ast.Load()), a.value], keywords=[])
    actions = [wrap]
    last = left.body[-1]
    text = "_pw_review_filter_controls(owner_id)"
    edits.append(source.insert_after(last, text))
    actions.append(lambda l=left: l.body.append(ast.parse(text).body[0]))
    trend = trends[0]
    heat = "_hm_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)"
    edits.append(source.insert_before(trend, heat))
    actions.append(lambda t=trend: (lambda b: b.insert(b.index(t), ast.parse(heat).body[0]))(body_list(parents, t)))
    return edits, actions


def plan_database(source, tree):
    init = function_named(tree, "init_db")
    dictionaries = [n for n in ast.walk(init) if isinstance(n, ast.Dict)
                    and any(isinstance(k, ast.Constant) and k.value == "horse_weight" for k in n.keys)]
    if len(dictionaries) != 1:
        raise ValueError("The checklist column list in init_db was not recognized.")
    dictionary = dictionaries[0]
    last = dictionary.values[-1]
    edit = (source.end(last), source.end(last), ", 'previous_horse_weight': 'REAL'")
    action = lambda d=dictionary: (d.keys.append(ast.Constant(value="previous_horse_weight")), d.values.append(ast.Constant(value="REAL")))
    return [edit], [action]


def replace_function(source, tree, name, text):
    old = function_named(tree, name)
    nodes = ast.parse(text).body
    edit = (source.line_start(old), source.line_end(old), source.function_text(text))
    def action(o=old, n=nodes):
        index = tree.body.index(o)
        tree.body[index:index + 1] = n
    return edit, action


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    names = {n.name for n in top_functions(tree)}
    if not PREREQUISITES <= names:
        raise ValueError("Run the earlier birthday and search scripts first (add-birthday, fix-birthday-and-search-criteria, fix-inputs20261212, make-changes-202612122200).")
    if "_pw_link" in names:
        return source_text, False, []
    main = function_named(tree, "main")
    edits, actions, notes = [], [], []
    for planner in (lambda: plan_database(source, tree), lambda: plan_race(source, tree, parents),
                    lambda: plan_editor(source, tree, parents), lambda: plan_review(source, tree, parents)):
        more_edits, more_actions = planner()
        edits += more_edits
        actions += more_actions
    more_edits, more_actions, more_notes = plan_exact(source, tree, parents)
    edits += more_edits
    actions += more_actions
    notes += more_notes
    for name, text in (("_bd_add_checklist", ADD_REPLACEMENT), ("_bd_reset_search_options", RESET_NEW)):
        edit, action = replace_function(source, tree, name, text)
        edits.append(edit)
        actions.append(action)
    helper_nodes = ast.parse(PW_HELPERS).body + ast.parse(HEAT_FNS).body
    edits.append((source.line_start(main), source.line_start(main), source.block(PW_HELPERS) + source.block(HEAT_FNS)))
    actions.append(lambda: tree.body.__setitem__(slice(tree.body.index(main), tree.body.index(main)), helper_nodes))
    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    for action in actions:
        action()
    updated = source_text
    for start, end, text in reversed(ordered):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<make-change-20261214>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the requested updates.")
    return updated, True, notes


def main():
    parser = argparse.ArgumentParser(description="Distance From-as-To, previous weight, and top-three heatmaps.")
    parser.add_argument("app_file", nargs="?", default="app.py")
    app = Path(parser.parse_args().app_file).resolve()
    if not app.is_file():
        raise SystemExit(f"Application file not found: {app}")
    original = app.read_bytes()
    try:
        updated, changed, notes = patch_source(original.decode("utf-8-sig"))
    except Exception as error:
        raise SystemExit(f"Validation failed. Application was not changed.\n{error}") from error
    if not changed:
        print("The 20261214 changes are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-change-20261214-{stamp}.bak")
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
    for note in notes:
        print("Note: " + note)
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
