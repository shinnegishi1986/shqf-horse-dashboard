#!/usr/bin/env python3
# scripts/bet-log-in-race-blog.py
# Race Blog ticket log.
#  * Every article card gets a "Ticket log" checkbox: list of that race's tickets (type, numbers and horses, bet, return,
#    net, Win/Lose) plus a form to add one. Ticket type is chosen from registered types or typed (new types are registered).
#    Add as many numbers as needed (1 / 1 2 / 1 2 3 ...); each number can have a registered horse or a newly typed horse,
#    which is registered in the horse list. Return 0 means the ticket lost.
#  * "Ticket Log Search" panel above the article list: winning bets (return above 0), losing bets (return 0), net profit,
#    net loss, filtered by horse number, number of horses in the race, distance, horse name, ticket type and venue, with
#    totals, the most recent match and a table.
# Run with Streamlit stopped: python scripts/bet-log-in-race-blog.py app.py   (a verified backup is made)
TK_BLOCK = r'''# RACE_BLOG_TICKET_LOG_V1
def _tk_ensure_schema():
    conn = _rf_db()
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS rb_ticket_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                normalized TEXT NOT NULL,
                UNIQUE(owner_id, normalized))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rb_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL REFERENCES rf_blog_posts(id),
                ticket_type_id INTEGER NOT NULL REFERENCES rb_ticket_types(id),
                amount INTEGER NOT NULL CHECK(amount >= 0),
                return_amount INTEGER NOT NULL CHECK(return_amount >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rb_ticket_selections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL REFERENCES rb_tickets(id),
                position INTEGER NOT NULL,
                horse_number INTEGER NOT NULL CHECK(horse_number BETWEEN 1 AND 99),
                horse_id INTEGER REFERENCES horses(id))""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rb_tickets_post ON rb_tickets(owner_id, post_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rb_ticket_selections_ticket ON rb_ticket_selections(ticket_id)")
    finally:
        conn.close()


def _tk_ticket_type_names(owner_id):
    return [row["name"] for row in _rf_rows("SELECT name FROM rb_ticket_types WHERE owner_id = ? ORDER BY name", (owner_id,))]


def _tk_horse_names(owner_id):
    return [row["horse_name"] for row in _rf_rows("SELECT horse_name FROM horses WHERE owner_id = ? ORDER BY horse_name", (owner_id,))]


def _tk_money(value, signed=False):
    sign = "+" if signed and value > 0 else ("-" if value < 0 else "")
    return f"{sign}¥{abs(int(value)):,}"


def _tk_result(amount, returned):
    if returned == 0:
        return "Lose", "red"
    if returned > amount:
        return "Win", "green"
    if returned == amount:
        return "Break even", "gray"
    return "Win, but lost money", "orange"


def _tk_save(owner_id, post_id, type_name, selections, amount, returned):
    type_name = " ".join(str(type_name or "").split())
    if not type_name or len(type_name) > 40:
        raise ValueError("Enter a ticket type of 1-40 characters.")
    if isinstance(amount, bool) or amount is None or int(amount) != amount or not 0 < int(amount) <= 1_000_000_000:
        raise ValueError("Enter a bet amount above 0.")
    if isinstance(returned, bool) or returned is None or int(returned) != returned or not 0 <= int(returned) <= 1_000_000_000:
        raise ValueError("Enter the return received. Enter 0 if the ticket lost.")
    amount, returned = int(amount), int(returned)
    cleaned = []
    for number, horse_name in selections:
        if number is None or int(number) != number or not 1 <= int(number) <= 99:
            raise ValueError("Every selection needs a horse number.")
        horse_name = " ".join(str(horse_name or "").split())
        if len(horse_name) > 100:
            raise ValueError("A horse name must be 100 characters or fewer.")
        cleaned.append((int(number), horse_name))
    if not cleaned:
        raise ValueError("Add at least one horse number.")
    _tk_ensure_schema()
    conn = _rf_db()
    try:
        with conn:
            post = conn.execute(
                "SELECT t.number_of_horses AS n FROM rf_blog_posts p JOIN rf_race_templates t ON t.id = p.template_id "
                "WHERE p.owner_id = ? AND p.id = ?", (owner_id, post_id)).fetchone()
            if post is None:
                raise ValueError("The article is unavailable for this account.")
            if post["n"] and any(number > post["n"] for number, _ in cleaned):
                raise ValueError(f"This race has {post['n']} horses. Use horse numbers from 1 to {post['n']}.")
            normalized = type_name.casefold()
            conn.execute("INSERT INTO rb_ticket_types(owner_id, name, normalized) VALUES (?, ?, ?) "
                         "ON CONFLICT(owner_id, normalized) DO NOTHING", (owner_id, type_name, normalized))
            type_id = conn.execute("SELECT id FROM rb_ticket_types WHERE owner_id = ? AND normalized = ?",
                                   (owner_id, normalized)).fetchone()["id"]
            known = {str(row["horse_name"]).strip().casefold(): row["id"]
                     for row in conn.execute("SELECT id, horse_name FROM horses WHERE owner_id = ?", (owner_id,))}
            ticket_id = conn.execute(
                "INSERT INTO rb_tickets(owner_id, post_id, ticket_type_id, amount, return_amount) VALUES (?, ?, ?, ?, ?)",
                (owner_id, post_id, type_id, amount, returned)).lastrowid
            for position, (number, horse_name) in enumerate(cleaned, 1):
                horse_id = None
                if horse_name:
                    horse_id = known.get(horse_name.casefold())
                    if horse_id is None:
                        horse_id = conn.execute("INSERT INTO horses(owner_id, horse_name) VALUES (?, ?)",
                                                (owner_id, horse_name)).lastrowid
                        known[horse_name.casefold()] = horse_id
                conn.execute("INSERT INTO rb_ticket_selections(ticket_id, position, horse_number, horse_id) VALUES (?, ?, ?, ?)",
                             (ticket_id, position, number, horse_id))
        return ticket_id
    finally:
        conn.close()


def _tk_delete(owner_id, ticket_id):
    conn = _rf_db()
    try:
        with conn:
            if conn.execute("SELECT 1 FROM rb_tickets WHERE owner_id = ? AND id = ?", (owner_id, ticket_id)).fetchone():
                conn.execute("DELETE FROM rb_ticket_selections WHERE ticket_id = ?", (ticket_id,))
                conn.execute("DELETE FROM rb_tickets WHERE owner_id = ? AND id = ?", (owner_id, ticket_id))
    finally:
        conn.close()


_TK_SELECT = """SELECT k.id, k.post_id, k.amount, k.return_amount, k.created_at, tt.name AS ticket_type,
        p.title, t.race_date, t.program_number, t.distance, t.number_of_horses, v.venue_name, rn.race_name
    FROM rb_tickets k
    JOIN rb_ticket_types tt ON tt.id = k.ticket_type_id
    JOIN rf_blog_posts p ON p.id = k.post_id AND p.owner_id = k.owner_id
    JOIN rf_race_templates t ON t.id = p.template_id
    LEFT JOIN venues v ON v.id = t.venue_id AND v.owner_id = t.owner_id
    LEFT JOIN race_names rn ON rn.id = t.race_name_id AND rn.owner_id = t.owner_id"""


def _tk_attach_picks(tickets):
    ids = [row["id"] for row in tickets]
    picks = {}
    if ids:
        marks = ",".join("?" for _ in ids)
        for row in _rf_rows(
                "SELECT s.ticket_id, s.horse_number, h.horse_name FROM rb_ticket_selections s "
                "LEFT JOIN horses h ON h.id = s.horse_id WHERE s.ticket_id IN (" + marks + ") ORDER BY s.ticket_id, s.position", ids):
            text = str(row["horse_number"]) + (f" ({row['horse_name']})" if row["horse_name"] else "")
            picks.setdefault(row["ticket_id"], []).append(text)
    for row in tickets:
        row["picks"] = ", ".join(picks.get(row["id"], []))
    return tickets


def _tk_post_tickets(owner_id, post_id):
    _tk_ensure_schema()
    rows = _rf_rows(_TK_SELECT + " WHERE k.owner_id = ? AND k.post_id = ? ORDER BY k.id", (owner_id, post_id))
    return _tk_attach_picks(rows)


_TK_RESULT_CHOICES = ["All bets", "Winning bets (return above ¥0)", "Losing bets (return ¥0)",
                      "Net profit (return above bet)", "Net loss (return below bet)"]


def _tk_search_rows(owner_id, result=None, ticket_types=None, horse_number=None, horses_in_race=None,
                    distance=None, horse_text="", venues=None, limit=500):
    _tk_ensure_schema()
    clauses, args = ["k.owner_id = ?"], [owner_id]
    if result == _TK_RESULT_CHOICES[1]:
        clauses.append("k.return_amount > 0")
    elif result == _TK_RESULT_CHOICES[2]:
        clauses.append("k.return_amount = 0")
    elif result == _TK_RESULT_CHOICES[3]:
        clauses.append("k.return_amount > k.amount")
    elif result == _TK_RESULT_CHOICES[4]:
        clauses.append("k.return_amount < k.amount")
    if ticket_types:
        clauses.append("tt.name IN (" + ",".join("?" for _ in ticket_types) + ")")
        args.extend(ticket_types)
    if venues:
        clauses.append("v.venue_name IN (" + ",".join("?" for _ in venues) + ")")
        args.extend(venues)
    if horse_number is not None:
        clauses.append("EXISTS (SELECT 1 FROM rb_ticket_selections s WHERE s.ticket_id = k.id AND s.horse_number = ?)")
        args.append(int(horse_number))
    if horses_in_race is not None:
        clauses.append("t.number_of_horses = ?")
        args.append(int(horses_in_race))
    if distance is not None:
        clauses.append("t.distance = ?")
        args.append(int(distance))
    if str(horse_text or "").strip():
        clauses.append("EXISTS (SELECT 1 FROM rb_ticket_selections s JOIN horses h ON h.id = s.horse_id "
                       "WHERE s.ticket_id = k.id AND instr(RF_CASEFOLD(h.horse_name), RF_CASEFOLD(?)) > 0)")
        args.append(str(horse_text).strip())
    sql = (_TK_SELECT + " WHERE " + " AND ".join(clauses) +
           " ORDER BY t.race_date DESC, t.program_number DESC, k.id DESC LIMIT ?")
    return _tk_attach_picks(_rf_rows(sql, args + [int(limit)]))


def _tk_choice_input(label, names, key, placeholder):
    import inspect
    try:
        parameters = inspect.signature(st.selectbox).parameters
    except (TypeError, ValueError):
        parameters = {}
    if "accept_new_options" in parameters:
        return st.selectbox(label, names, index=None, accept_new_options=True, key=key, placeholder=placeholder) or ""
    chosen = st.selectbox(label + " — registered", [""] + list(names), key=key + "_pick",
                          format_func=lambda value: value or "(none)")
    typed = st.text_input(label + " — or type a new one", key=key + "_typed")
    return typed.strip() or chosen or ""


def _tk_adjust(count_key, change, maximum):
    st.session_state[count_key] = max(1, min(maximum, int(st.session_state.get(count_key, 1)) + change))


def _tk_article_panel(owner_id, post, template):
    _tk_ensure_schema()
    post_id = post["id"]
    maximum = int(template["number_of_horses"]) if template and template.get("number_of_horses") else 18
    notice = st.session_state.pop(f"tk_notice_{owner_id}_{post_id}", None)
    if notice:
        st.success(notice)
    tickets = _tk_post_tickets(owner_id, post_id)
    if tickets:
        bet = sum(t["amount"] for t in tickets)
        back = sum(t["return_amount"] for t in tickets)
        st.markdown(f"**Tickets: {len(tickets)}** · Bet {_tk_money(bet)} · Return {_tk_money(back)} · Net {_tk_money(back - bet, True)}")
        for ticket in tickets:
            label, colour = _tk_result(ticket["amount"], ticket["return_amount"])
            net = ticket["return_amount"] - ticket["amount"]
            st.markdown(f"**{ticket['ticket_type']}** · {ticket['picks']} · Bet {_tk_money(ticket['amount'])} · "
                        f"Return {_tk_money(ticket['return_amount'])} · Net {_tk_money(net, True)} · :{colour}[**{label}**]")
            if st.checkbox(f"Delete ticket #{ticket['id']}", key=f"tk_del_{owner_id}_{ticket['id']}"):
                if st.button("Confirm delete", key=f"tk_del_go_{owner_id}_{ticket['id']}"):
                    _tk_delete(owner_id, ticket["id"])
                    st.session_state.pop(f"tk_del_{owner_id}_{ticket['id']}", None)
                    st.rerun()
    else:
        st.caption("No tickets logged for this race yet.")
    generation = st.session_state.get(f"tk_gen_{owner_id}_{post_id}", 0)
    base = f"tk_{owner_id}_{post_id}_{generation}"
    count_key = base + "_count"
    st.session_state.setdefault(count_key, 1)
    st.markdown("**Add a ticket**")
    ticket_type = _tk_choice_input("Ticket type (e.g. 単勝, 複勝, 馬連)", _tk_ticket_type_names(owner_id), base + "_type",
                                   "Choose a registered type or type a new one")
    horse_names = _tk_horse_names(owner_id)
    selections = []
    for index in range(int(st.session_state[count_key])):
        left, right = st.columns([1, 3])
        with left:
            number = st.number_input(f"Number {index + 1}", min_value=1, max_value=maximum, value=None, step=1,
                                     key=f"{base}_number_{index}")
        with right:
            horse = _tk_choice_input(f"Horse for number {index + 1} — optional", horse_names, f"{base}_horse_{index}",
                                     "Choose a registered horse or type a new name")
        selections.append((number, horse))
    add_col, remove_col = st.columns(2)
    add_col.button("Add another number", key=base + "_add", on_click=_tk_adjust, args=(count_key, 1, maximum))
    remove_col.button("Remove last number", key=base + "_remove", on_click=_tk_adjust, args=(count_key, -1, maximum))
    amount = st.number_input("Bet amount (¥)", min_value=0, max_value=1_000_000_000, value=None, step=100, key=base + "_amount")
    returned = st.number_input("Return received (¥) — enter 0 if the ticket lost", min_value=0, max_value=1_000_000_000,
                               value=None, step=100, key=base + "_return")
    if st.button("Save ticket", key=base + "_save"):
        try:
            _tk_save(owner_id, post_id, ticket_type, selections, amount, returned)
        except Exception as error:
            st.error(f"Ticket was not saved: {error}")
        else:
            st.session_state[f"tk_gen_{owner_id}_{post_id}"] = generation + 1
            st.session_state[f"tk_notice_{owner_id}_{post_id}"] = "Ticket saved."
            st.rerun()


def _tk_search_panel(owner_id):
    import pandas as pd
    with st.expander("Ticket Log Search — winning and losing bets", expanded=False):
        _tk_ensure_schema()
        left, right = st.columns(2)
        with left:
            result = st.selectbox("Result", _TK_RESULT_CHOICES, key=f"tk_s_result_{owner_id}")
            horse_number = st.number_input("Bet on horse number", min_value=1, max_value=99, value=None, step=1,
                                           key=f"tk_s_number_{owner_id}")
            distance = st.number_input("Race distance (m)", min_value=1, max_value=5000, value=None, step=100,
                                       key=f"tk_s_distance_{owner_id}")
        with right:
            horses_in_race = st.number_input("Number of horses in race", min_value=1, max_value=18, value=None, step=1,
                                             key=f"tk_s_field_{owner_id}")
            horse_text = st.text_input("Horse name contains", key=f"tk_s_horse_{owner_id}")
            ticket_types = st.multiselect("Ticket type", _tk_ticket_type_names(owner_id), key=f"tk_s_type_{owner_id}",
                                          placeholder="All ticket types")
        venue_names = [r["venue_name"] for r in _rf_rows(
            "SELECT DISTINCT v.venue_name FROM rf_race_templates t JOIN venues v ON v.id = t.venue_id AND v.owner_id = t.owner_id "
            "WHERE t.owner_id = ? ORDER BY v.venue_name", (owner_id,))]
        venues = st.multiselect("Venue", venue_names, key=f"tk_s_venue_{owner_id}", placeholder="All venues")
        rows = _tk_search_rows(owner_id, result, ticket_types, horse_number, horses_in_race, distance, horse_text, venues)
        if not rows:
            st.info("No tickets match these conditions.")
            return
        bet = sum(r["amount"] for r in rows)
        back = sum(r["return_amount"] for r in rows)
        hits = sum(1 for r in rows if r["return_amount"] > 0)
        st.markdown(f"**{len(rows):,} ticket(s)** · Bet {_tk_money(bet)} · Return {_tk_money(back)} · Net {_tk_money(back - bet, True)} · "
                    f"Winning tickets {hits:,} ({hits / len(rows):.0%})")
        latest = rows[0]
        try:
            from datetime import date
            ago = (date.today() - date.fromisoformat(str(latest["race_date"])[:10])).days
            ago_text = f" ({ago:,} days ago)"
        except ValueError:
            ago_text = ""
        st.markdown(f"**Most recent match:** {latest['race_date']}{ago_text} · {latest['venue_name'] or '(Venue not set)'} "
                    f"R{latest['program_number']} {latest['race_name'] or ''} · {latest['distance']}m · "
                    f"{latest['number_of_horses']} horses · {latest['ticket_type']} {latest['picks']}")
        table = pd.DataFrame([{
            "Race date": str(r["race_date"]), "Venue": r["venue_name"] or "", "R": int(r["program_number"]),
            "Race": r["race_name"] or "", "Distance (m)": int(r["distance"]), "Horses": int(r["number_of_horses"]),
            "Ticket": r["ticket_type"], "Numbers (horses)": r["picks"], "Bet (¥)": int(r["amount"]),
            "Return (¥)": int(r["return_amount"]), "Net (¥)": int(r["return_amount"] - r["amount"]),
            "Result": _tk_result(r["amount"], r["return_amount"])[0], "Article": r["title"],
        } for r in rows])
        st.dataframe(table, hide_index=True, use_container_width=True)
        if len(rows) >= 500:
            st.caption("Showing the 500 most recent matching tickets. Add conditions to narrow the search.")
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("_rb_page", "_rbl_render", "_rb_edit_article", "_rf_db", "_rf_rows")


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

    def segment(self, node):
        start, end = self.span(node)
        return self.source[start:end].replace("\r\n", "\n")

    def out(self, text):
        return text.replace("\n", self.newline) if self.newline != "\n" else text


def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError(f"{label}: the expected code was not found exactly once. The app may differ from the expected version.")
    return text.replace(old, new, 1)


def before_line(text, needle, statements, label):
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        raise ValueError(f"{label}: the expected line was not found exactly once.")
    line = lines[hits[0]]
    indent = line[:len(line) - len(line.lstrip(" "))]
    lines[hits[0]:hits[0]] = [indent + statement for statement in statements]
    return "\n".join(lines)


def patch_source(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    missing = [name for name in REQUIRED if name not in functions]
    if missing:
        raise ValueError("This app.py is missing: " + ", ".join(missing) + ". Install the Race Blog scripts first.")
    if "_tk_article_panel" in functions:
        return source_text, False
    edits = []

    def rewrite(name, old, new):
        node = functions[name]
        body = replace_once(text.segment(node), old, new, name)
        start, end = text.span(node)
        edits.append((start, end, text.out(body)))
        parsed = ast.parse(body).body[0]
        parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed

    edit_call = "                _rb_edit_article(\n                    owner_id,\n                    post,\n                    templates,\n                )\n"
    rewrite("_rbl_render", edit_call, edit_call + '\n            if st.checkbox("Ticket log", key=prefix + "_tickets"):\n'
            '                _tk_article_panel(owner_id, post, templates.get(post["template_id"]))\n')
    rewrite("_rb_page", "    _rbl_render(owner_id, templates)\n", "    _tk_search_panel(owner_id)\n    _rbl_render(owner_id, templates)\n")

    page = functions["_rb_page"]
    edits.append((text.starts[page.lineno - 1], text.starts[page.lineno - 1], text.out(TK_BLOCK.strip() + "\n\n\n")))
    current = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_rb_page")
    tree.body[tree.body.index(current):tree.body.index(current)] = ast.parse(TK_BLOCK).body

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<bet-log-in-race-blog>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the Race Blog ticket log.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add the Race Blog ticket log.")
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
        print("The Race Blog ticket log is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-ticket-log-{stamp}.bak")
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
    print("Restart Streamlit to apply the change. The ticket tables are created automatically the first time they are used.")


if __name__ == "__main__":
    main()
