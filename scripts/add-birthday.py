#!/usr/bin/env python3
# scripts/add-birthday.py
#
# Adds horse birthdays:
#   - Horses page: type or choose a birthday for each registered horse
#   - Race Checklist: birthday input (prefilled from the horse), days since birthday on race day,
#     and automatic saving of the birthday to the horse when the checklist is saved
#   - Checklist Review: From/To days-since-birthday search and a Days Since Birthday table column
#
# Stop Streamlit before running: python scripts/add-birthday.py app.py
# Creates a verified timestamped app.py backup and a horse_birthdays table on first use.
# Existing checklist records are not changed.
RUNTIME = r'''# HORSE_BIRTHDAY_V1
_BD_MIN_DATE = (1980, 1, 1)


def _bd_parse(value):
    from datetime import date, datetime
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip().replace("/", "-")[:10])
    except ValueError:
        return None


def _bd_days(birthday, race_day):
    born, race = _bd_parse(birthday), _bd_parse(race_day)
    if born is None or race is None or race < born:
        return None
    return (race - born).days


def _bd_age_text(days):
    return f"{days:,} days (about {days / 365.25:.1f} years)"


def _bd_connect():
    conn = get_db_connection()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS horse_birthdays ("
        "owner_id INTEGER NOT NULL, horse_id INTEGER NOT NULL, birthday TEXT NOT NULL, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (owner_id, horse_id))"
    )
    return conn


def _bd_map(owner_id):
    from contextlib import closing
    with closing(_bd_connect()) as conn:
        rows = conn.execute(
            "SELECT b.horse_id AS horse_id, b.birthday AS birthday FROM horse_birthdays b "
            "JOIN horses h ON h.id = b.horse_id AND h.owner_id = b.owner_id WHERE b.owner_id = ?",
            (owner_id,),
        ).fetchall()
    result = {}
    for row in rows:
        day = _bd_parse(row["birthday"])
        if day is not None:
            result[row["horse_id"]] = day
    return result


def _bd_get(owner_id, horse_id):
    return _bd_map(owner_id).get(horse_id) if horse_id is not None else None


def _bd_set(owner_id, horse_id, birthday):
    from contextlib import closing
    from datetime import date
    day = _bd_parse(birthday)
    if day is None:
        raise ValueError("Enter a valid birthday.")
    if day < date(*_BD_MIN_DATE) or day > date.today():
        raise ValueError("Birthday must be between 1980-01-01 and today.")
    with closing(_bd_connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM horses WHERE id = ? AND owner_id = ?", (horse_id, owner_id)).fetchone() is None:
            raise ValueError("The horse is no longer registered.")
        conn.execute(
            "INSERT INTO horse_birthdays (owner_id, horse_id, birthday) VALUES (?, ?, ?) "
            "ON CONFLICT(owner_id, horse_id) DO UPDATE SET birthday = excluded.birthday, "
            "updated_at = CURRENT_TIMESTAMP",
            (owner_id, horse_id, day.isoformat()),
        )


def _bd_clear(owner_id, horse_id):
    from contextlib import closing
    with closing(_bd_connect()) as conn, conn:
        conn.execute("DELETE FROM horse_birthdays WHERE owner_id = ? AND horse_id = ?", (owner_id, horse_id))


def _bd_review_checklists(owner_id, checklists):
    birthdays = _bd_map(owner_id)
    enriched = []
    for entry in checklists:
        item = dict(entry)
        born = birthdays.get(item.get("horse_id"))
        item["horse_birthday"] = born.isoformat() if born else ""
        item["horse_age_days"] = _bd_days(born, item.get("date_of_race"))
        enriched.append(item)
    stored_from = f"bd_age_stored_from_{owner_id}"
    stored_to = f"bd_age_stored_to_{owner_id}"
    widget_from = f"bd_age_widget_from_{owner_id}"
    widget_to = f"bd_age_widget_to_{owner_id}"
    for stored, widget in ((stored_from, widget_from), (stored_to, widget_to)):
        if widget not in st.session_state and st.session_state.get(stored) is not None:
            st.session_state[widget] = st.session_state[stored]
    active = st.session_state.get(stored_from) is not None or st.session_state.get(stored_to) is not None
    with st.expander("🎂 Days since horse birthday (on race day)", expanded=active):
        left, right = st.columns(2)
        with left:
            minimum = st.number_input("From days", min_value=0, max_value=36500, value=None, step=1,
                                      placeholder="No minimum", key=widget_from)
        with right:
            maximum = st.number_input("To days", min_value=0, max_value=36500, value=None, step=1,
                                      placeholder="No maximum", key=widget_to)
        st.session_state[stored_from] = minimum
        st.session_state[stored_to] = maximum
        if minimum is None and maximum is None:
            known = sum(1 for item in enriched if item["horse_age_days"] is not None)
            st.caption(f"{known} of {len(enriched)} checklists have a birthday-based age. "
                       "Leave both fields empty to show all checklists. Rows without a birthday are excluded while a range is set.")
            return enriched
        if minimum is not None and maximum is not None and minimum > maximum:
            st.warning("From days is greater than To days, so no checklist can match.")
            return []
        matched = [
            item for item in enriched
            if item["horse_age_days"] is not None
            and (minimum is None or item["horse_age_days"] >= minimum)
            and (maximum is None or item["horse_age_days"] <= maximum)
        ]
        unknown = sum(1 for item in enriched if item["horse_age_days"] is None)
        st.caption(f"{len(matched)} of {len(enriched)} checklists match. {unknown} without a usable birthday are excluded. "
                   "This range applies to the first and second filter.")
        return matched


def _bd_race_birthday_input(owner_id, horse_name, race_date, key):
    from datetime import date
    name = " ".join(str(horse_name or "").split())
    horse_id = find_template_item_id("horse", owner_id, name) if name else None
    template_birthday = _bd_get(owner_id, horse_id)
    if template_birthday is not None and template_birthday > date.today():
        template_birthday = None
    token_key = key + "_prefill"
    token = (name.casefold(), template_birthday)
    if st.session_state.get(token_key) != token:
        st.session_state[key] = template_birthday
        st.session_state[token_key] = token
    birthday = st.date_input(
        "Horse Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, help="Filled from the Horses birthday when available. It is saved to the horse when the checklist is saved.",
    )
    if birthday is None:
        st.caption("Enter a birthday to calculate days since birthday on race day.")
    elif race_date is None:
        st.caption("Choose the race date to calculate days since birthday.")
    elif birthday > race_date:
        st.error("Horse birthday is after the race date.")
    else:
        st.caption("Days since birthday on race day: " + _bd_age_text((race_date - birthday).days))
    st.session_state["_bd_pending"] = {"owner": owner_id, "birthday": birthday, "race_date": race_date}
    return birthday


def _bd_add_checklist(function, *args, **kwargs):
    pending = st.session_state.get("_bd_pending") or {}
    owner_id = kwargs.get("owner_id", args[0] if args else None)
    horse_id = kwargs.get("horse_id", args[1] if len(args) > 1 else None)
    birthday = pending.get("birthday") if pending.get("owner") == owner_id else None
    race_date = pending.get("race_date")
    if birthday is not None and race_date is not None and birthday > race_date:
        return (False, "Horse birthday cannot be after the race date.")
    result = function(*args, **kwargs)
    if (birthday is not None and horse_id is not None and isinstance(result, (tuple, list))
            and result and result[0] is True):
        try:
            _bd_set(owner_id, horse_id, birthday)
        except Exception as error:
            st.warning(f"The checklist was saved, but the horse birthday could not be saved: {error}")
    return result


def _bd_horse_birthday_section(owner_id):
    from datetime import date
    prefix = f"bd_horses_{owner_id}_"
    rev = st.session_state.get(prefix + "rev", 0)
    st.divider()
    st.subheader("Horse birthdays")
    st.caption("Birthdays calculate days since birthday on race day in Race Checklist and Checklist Review.")
    message = st.session_state.pop(prefix + "message", None)
    if message:
        st.success(message)
    horses = list(get_user_horses(owner_id))
    if not horses:
        st.info("Register a horse first.")
        return
    birthdays = _bd_map(owner_id)
    names = {row["id"]: row["horse_name"] for row in horses}
    select_key = prefix + "horse"
    if select_key in st.session_state and st.session_state[select_key] not in names:
        st.session_state[select_key] = None
    horse_id = st.selectbox(
        "Horse", list(names), index=None, key=select_key, placeholder="Choose a horse",
        format_func=lambda item: names[item] + (f" ({birthdays[item].isoformat()})" if item in birthdays else ""),
    )
    if horse_id is not None:
        current = birthdays.get(horse_id)
        typed = st.date_input(
            "Birthday", value=current, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
            key=f"{prefix}date_{horse_id}_{rev}", format="YYYY/MM/DD",
            help="Type a date such as 2022/03/15 or choose it from the calendar.",
        )
        if typed is not None:
            st.caption("Days since birthday today: " + _bd_age_text((date.today() - typed).days))
        save_column, clear_column = st.columns(2)
        with save_column:
            if st.button("Save birthday", type="primary", width="stretch", key=f"{prefix}save_{horse_id}", disabled=typed is None):
                try:
                    _bd_set(owner_id, horse_id, typed)
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state[prefix + "rev"] = rev + 1
                    st.session_state[prefix + "message"] = "Birthday saved."
                    st.rerun()
        with clear_column:
            if st.button("Clear birthday", width="stretch", key=f"{prefix}clear_{horse_id}", disabled=current is None):
                _bd_clear(owner_id, horse_id)
                st.session_state[prefix + "rev"] = rev + 1
                st.session_state[prefix + "message"] = "Birthday cleared."
                st.rerun()
    rows = [
        {"Horse": names[item], "Birthday": born.isoformat(), "Days since birthday today": (date.today() - born).days}
        for item, born in sorted(birthdays.items(), key=lambda pair: names.get(pair[0], "").casefold()) if item in names
    ]
    st.caption(f"{len(rows)} of {len(names)} horses have a birthday.")
    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)


def _bd_horse_birthday_page():
    owner_id = st.session_state.get("user_id")
    st.header("Horse Birthdays")
    if owner_id is None:
        st.info("Sign in to edit horse birthdays.")
        return
    _bd_horse_birthday_section(owner_id)


def _bd_menu_options(options):
    pages = list(options)
    if "Horse Birthdays" not in pages:
        pages.append("Horse Birthdays")
    return pages
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = {"_bd_review_checklists", "_bd_race_birthday_input", "_bd_add_checklist",
            "_bd_horse_birthday_section", "_bd_horse_birthday_page", "_bd_set", "_bd_map"}
EXCLUDED_WORDS = ("owner", "prize", "review", "checklist", "race", "jockey", "note", "trainer", "stallion", "venue")
NOTES = []


class Source:
    def __init__(self, text):
        self.text = text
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

    def segment(self, node):
        return self.text[self.start(node):self.end(node)]

    def eol(self, lineno):
        line = self.lines[lineno - 1]
        return line[len(line.rstrip("\r\n")):] or "\n"

    def indent(self, lineno):
        line = self.lines[lineno - 1]
        return line[:len(line) - len(line.lstrip(" \t"))]

    def after_statement(self, statement, text):
        line_end = self.starts[statement.end_lineno - 1] + len(self.lines[statement.end_lineno - 1])
        eol = self.eol(statement.end_lineno)
        prefix = "" if self.lines[statement.end_lineno - 1].endswith(("\n", "\r")) else eol
        indent = self.indent(statement.lineno)
        return (line_end, line_end, prefix + "".join(indent + part + eol for part in text.splitlines()))

    def before_statement(self, statement, text):
        position = self.starts[statement.lineno - 1]
        eol = self.eol(statement.lineno)
        indent = self.indent(statement.lineno)
        return (position, position, "".join(indent + part + eol for part in text.splitlines()))


def function(tree, name):
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(found) != 1:
        raise ValueError(f"Expected one {name}; found {len(found)}.")
    return found[0]


def line_start(source, node):
    first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return source.starts[first - 1]


def parent_map(tree):
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


def replace_node(parents, old, new):
    parent = parents[old]
    for field, value in ast.iter_fields(parent):
        if value is old:
            setattr(parent, field, new)
            return
        if isinstance(value, list) and any(item is old for item in value):
            value[[i for i, item in enumerate(value) if item is old][0]] = new
            return
    raise ValueError("Cannot update the source tree.")


def statement_list(parents, statement):
    parent = parents[statement]
    for field in ("body", "orelse", "finalbody"):
        value = getattr(parent, field, None)
        if isinstance(value, list) and any(item is statement for item in value):
            return value
    raise ValueError("Cannot place a statement.")


def calls_named(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


def assigned(root, name):
    return [n for n in ast.walk(root) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]


def horse_branches(main):
    found = []
    for node in ast.walk(main):
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
            continue
        test = node.test
        if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq) or not isinstance(test.comparators[0], ast.Constant):
            continue
        value = test.comparators[0].value
        if isinstance(value, str) and "horse" in value.casefold() and not any(w in value.casefold() for w in EXCLUDED_WORDS):
            found.append(node)
    return found


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    parents = parent_map(tree)
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    present = {n for n in names if n.startswith("_bd_")}
    if present:
        if not REQUIRED <= present:
            raise ValueError("Conflicting or incomplete horse birthday helpers already exist.")
        return source_text, False, []
    for name in ("get_db_connection", "find_template_item_id", "get_user_horses", "main"):
        function(tree, name)
    review = function(tree, "render_checklist_review_page")
    race = function(tree, "render_race_checklist_page")
    main = function(tree, "main")
    edits, ast_actions, notes = [], [], []

    review_calls = calls_named(review, "get_user_checklists")
    if len(review_calls) != 1 or len(review_calls[0].args) != 1 or review_calls[0].keywords:
        raise ValueError("Cannot uniquely identify the Checklist Review checklist loader.")
    call = review_calls[0]
    owner_text = source.segment(call.args[0])
    edits += [(source.start(call), source.start(call), f"_bd_review_checklists({owner_text}, "), (source.end(call), source.end(call), ")")]
    ast_actions.append(lambda c=call, a=call.args[0]: replace_node(
        parents, c, ast.Call(func=ast.Name(id="_bd_review_checklists", ctx=ast.Load()), args=[ast.parse(owner_text, mode="eval").body, c], keywords=[])))

    horse_assign = assigned(race, "selected_horse_idx")
    date_assign = assigned(race, "date_of_race")
    if len(horse_assign) != 1 or len(date_assign) != 1 or horse_assign[0].lineno >= date_assign[0].lineno:
        raise ValueError("Cannot identify the Race Checklist horse and race date inputs.")
    if not calls_named(race, "registration_key") or not any(isinstance(n, ast.Name) and n.id == "owner_id" for n in ast.walk(race)):
        raise ValueError("Race Checklist does not expose registration_key and owner_id.")
    statement_text = "_bd_race_birthday_input(owner_id, selected_horse_idx, date_of_race, registration_key('horse_birthday'))"
    edits.append(source.after_statement(date_assign[0], statement_text))
    ast_actions.append(lambda s=date_assign[0]: (lambda body: body.insert(body.index(s) + 1, ast.parse(statement_text).body[0]))(statement_list(parents, s)))

    add_calls = calls_named(race, "add_checklist")
    if len(add_calls) != 1:
        raise ValueError("Cannot uniquely identify the Race Checklist save call.")
    add_call = add_calls[0]
    paren = source.text.index("(", source.end(add_call.func))
    if source.text[source.end(add_call.func):paren].strip():
        raise ValueError("Unexpected add_checklist call formatting.")
    edits += [(source.start(add_call.func), source.end(add_call.func), "_bd_add_checklist"), (paren + 1, paren + 1, "add_checklist, ")]
    ast_actions.append(lambda c=add_call: (setattr(c.func, "id", "_bd_add_checklist"), c.args.insert(0, ast.Name(id="add_checklist", ctx=ast.Load()))))

    summary = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build_summary_dataframe"]
    safe = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_review_arrow_safe_summary"]
    dicts = [d for f in summary for d in ast.walk(f) if isinstance(d, ast.Dict)
             and any(isinstance(k, ast.Constant) and k.value == "Days Since Last Race" for k in d.keys)]
    sets = [s for f in safe for s in ast.walk(f) if isinstance(s, ast.Set)
            and any(isinstance(e, ast.Constant) and e.value == "Days Since Last Race" for e in s.elts)]
    uses_entry = bool(summary) and any(isinstance(n, ast.Name) and n.id == "entry" for n in ast.walk(summary[0]))
    if len(dicts) == 1 and len(sets) == 1 and uses_entry:
        dictionary = dicts[0]
        index = [i for i, k in enumerate(dictionary.keys) if isinstance(k, ast.Constant) and k.value == "Days Since Last Race"][0]
        value = dictionary.values[index]
        edits.append((source.end(value), source.end(value), ", 'Days Since Birthday': entry.get('horse_age_days')"))
        ast_actions.append(lambda d=dictionary, i=index: (d.keys.insert(i + 1, ast.Constant(value="Days Since Birthday")),
                           d.values.insert(i + 1, ast.parse("entry.get('horse_age_days')", mode="eval").body)))
        element = [e for e in sets[0].elts if isinstance(e, ast.Constant) and e.value == "Days Since Last Race"][0]
        edits.append((source.end(element), source.end(element), ', "Days Since Birthday"'))
        ast_actions.append(lambda s=sets[0], e=element: s.elts.insert(s.elts.index(e) + 1, ast.Constant(value="Days Since Birthday")))
    else:
        notes.append("The Checklist Review table layout was not recognized, so the Days Since Birthday column was not added. The From/To search still works.")

    branches = horse_branches(main)
    if len(branches) == 1:
        body = branches[0].body
        last = body[-1]
        if isinstance(last, ast.Return):
            edits.append(source.before_statement(last, "_bd_horse_birthday_section(st.session_state.user_id)"))
            ast_actions.append(lambda b=body: b.insert(len(b) - 1, ast.parse("_bd_horse_birthday_section(st.session_state.user_id)").body[0]))
        else:
            edits.append(source.after_statement(last, "_bd_horse_birthday_section(st.session_state.user_id)"))
            ast_actions.append(lambda b=body: b.append(ast.parse("_bd_horse_birthday_section(st.session_state.user_id)").body[0]))
    else:
        menus = [n for n in main.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                 and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) in {"_hcm_menu", "st.sidebar.radio"}]
        logout = [i for i, n in enumerate(main.body) if isinstance(n, ast.If) and any(
            isinstance(c, ast.Call) and ast.unparse(c.func) == "st.sidebar.button" and any(
                isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.casefold() == "logout" for a in c.args)
            for c in ast.walk(n.test))]
        if len(menus) != 1 or len(logout) != 1:
            raise ValueError("Cannot find the horse template page or the sidebar menu. Share the current Horses page code so the birthday field can be attached.")
        menu = menus[0].value
        target = menu.args[1] if len(menu.args) >= 2 else next((k.value for k in menu.keywords if k.arg == "options"), None)
        if target is None:
            raise ValueError("Cannot identify the sidebar menu options.")
        page_name = menus[0].targets[0].id
        edits += [(source.start(target), source.start(target), "_bd_menu_options("), (source.end(target), source.end(target), ")")]
        def wrap_menu(t=target):
            replace_node(parents, t, ast.Call(func=ast.Name(id="_bd_menu_options", ctx=ast.Load()), args=[t], keywords=[]))
        ast_actions.append(wrap_menu)
        route = f"if {page_name} == 'Horse Birthdays':\n    _bd_horse_birthday_page()\n    return"
        edits.append(source.after_statement(main.body[logout[0]], route))
        ast_actions.append(lambda i=logout[0]: main.body.insert(i + 1, ast.parse(route).body[0]))
        notes.append("The Horses page was not recognized, so a Horse Birthdays sidebar page was added instead.")

    newline = "\r\n" if "\r\n" in source_text else "\n"
    helper_text = RUNTIME.strip().replace("\n", newline) + newline * 3
    edits.append((line_start(source, main), line_start(source, main), helper_text))
    helper_nodes = ast.parse(RUNTIME).body
    ast_actions.append(lambda: tree.body.__setitem__(slice(tree.body.index(main), tree.body.index(main)), helper_nodes))

    for action in ast_actions:
        action()
    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, text in reversed(ordered):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<add-birthday>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the birthday integration.")
    return updated, True, notes


def main():
    parser = argparse.ArgumentParser(description="Add horse birthdays, race-day age calculation, and Checklist Review day-range search.")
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
        print("Horse birthdays are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-add-birthday-{stamp}.bak")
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
    print("Added horse birthdays, race-day age calculation, and a Checklist Review day-range search.")
    print("A horse_birthdays table is created on first use. Existing records are not changed.")
    print("Restart Streamlit to apply the change.")


if __name__ == "__main__":
    main()
