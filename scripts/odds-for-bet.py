#!/usr/bin/env python3
# scripts/odds-for-bet.py
# Requires scripts/bet-log-in-race-blog.py.
# Race Blog ticket log: each ticket gets an optional "Odds" field (1.0 or higher, one decimal) between Bet amount and Return.
# It is shown on the ticket line and as an "Odds" column in Ticket Log Search, which also gets "Odds from" and "Odds to"
# boxes (either or both). Tickets without odds are left out when an odds range is set. Existing tickets keep working.
# Run with Streamlit stopped: python scripts/odds-for-bet.py app.py   (a verified backup is made)
HELPER = r'''def _tk_odds_text(row):
    value = row.get("odds")
    return f" · Odds {float(value):g}" if value is not None else ""
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("_tk_ensure_schema", "_tk_save", "_tk_search_rows", "_tk_article_panel", "_tk_search_panel")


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
        raise ValueError("Run scripts/bet-log-in-race-blog.py first (missing: " + ", ".join(missing) + ").")
    if "_tk_odds_text" in functions:
        return source_text, False
    select = next((n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_TK_SELECT" for t in n.targets)), None)
    if select is None:
        raise ValueError("_TK_SELECT was not found.")
    edits = []

    def rewrite(node, label, steps):
        body = text.segment(node)
        for old, new in steps:
            body = replace_once(body, old, new, label)
        start, end = text.span(node)
        edits.append((start, end, text.out(body)))
        parsed = ast.parse(body).body[0]
        tree.body[tree.body.index(node)] = parsed

    rewrite(functions["_tk_ensure_schema"], "_tk_ensure_schema", [(
        '            conn.execute("CREATE INDEX IF NOT EXISTS idx_rb_ticket_selections_ticket ON rb_ticket_selections(ticket_id)")\n',
        '            conn.execute("CREATE INDEX IF NOT EXISTS idx_rb_ticket_selections_ticket ON rb_ticket_selections(ticket_id)")\n'
        '            if "odds" not in {row["name"] for row in conn.execute("PRAGMA table_info(rb_tickets)")}:\n'
        '                conn.execute("ALTER TABLE rb_tickets ADD COLUMN odds REAL")\n')])
    rewrite(functions["_tk_save"], "_tk_save", [
        ("def _tk_save(owner_id, post_id, type_name, selections, amount, returned):",
         "def _tk_save(owner_id, post_id, type_name, selections, amount, returned, odds=None):"),
        ("    amount, returned = int(amount), int(returned)\n",
         "    amount, returned = int(amount), int(returned)\n"
         "    if odds is not None:\n"
         "        if isinstance(odds, bool) or not 1.0 <= float(odds) <= 100000:\n"
         "            raise ValueError(\"Odds must be between 1.0 and 100000, or left empty.\")\n"
         "        odds = round(float(odds), 1)\n"),
        ('"INSERT INTO rb_tickets(owner_id, post_id, ticket_type_id, amount, return_amount) VALUES (?, ?, ?, ?, ?)",\n'
         '                (owner_id, post_id, type_id, amount, returned)).lastrowid',
         '"INSERT INTO rb_tickets(owner_id, post_id, ticket_type_id, amount, return_amount, odds) VALUES (?, ?, ?, ?, ?, ?)",\n'
         '                (owner_id, post_id, type_id, amount, returned, odds)).lastrowid'),
    ])
    rewrite(select, "_TK_SELECT", [("SELECT k.id, k.post_id, k.amount, k.return_amount, k.created_at,",
                                    "SELECT k.id, k.post_id, k.amount, k.return_amount, k.odds, k.created_at,")])
    rewrite(functions["_tk_search_rows"], "_tk_search_rows", [
        ('horse_text="", venues=None, limit=500):', 'horse_text="", venues=None, odds_min=None, odds_max=None, limit=500):'),
        ('    sql = (_TK_SELECT + " WHERE "',
         '    if odds_min is not None:\n        clauses.append("k.odds >= ?")\n        args.append(float(odds_min))\n'
         '    if odds_max is not None:\n        clauses.append("k.odds <= ?")\n        args.append(float(odds_max))\n'
         '    sql = (_TK_SELECT + " WHERE "'),
    ])
    panel = functions["_tk_article_panel"]
    rewrite(panel, "_tk_article_panel", [
        ("f\"**{ticket['ticket_type']}** · {ticket['picks']} · Bet {_tk_money(ticket['amount'])} · \"",
         "f\"**{ticket['ticket_type']}** · {ticket['picks']}{_tk_odds_text(ticket)} · Bet {_tk_money(ticket['amount'])} · \""),
        ('    returned = st.number_input("Return received',
         '    odds = st.number_input("Odds — optional", min_value=1.0, max_value=100000.0, value=None, step=0.1, format="%.1f", key=base + "_odds")\n'
         '    returned = st.number_input("Return received'),
        ("_tk_save(owner_id, post_id, ticket_type, selections, amount, returned)",
         "_tk_save(owner_id, post_id, ticket_type, selections, amount, returned, odds=odds)"),
    ])
    rewrite(functions["_tk_search_panel"], "_tk_search_panel", [
        ('        venues = st.multiselect("Venue", venue_names, key=f"tk_s_venue_{owner_id}", placeholder="All venues")\n',
         '        venues = st.multiselect("Venue", venue_names, key=f"tk_s_venue_{owner_id}", placeholder="All venues")\n'
         '        odds_from_col, odds_to_col = st.columns(2)\n'
         '        with odds_from_col:\n'
         '            odds_min = st.number_input("Odds from", min_value=1.0, max_value=100000.0, value=None, step=0.1, format="%.1f", key=f"tk_s_odds_from_{owner_id}")\n'
         '        with odds_to_col:\n'
         '            odds_max = st.number_input("Odds to", min_value=1.0, max_value=100000.0, value=None, step=0.1, format="%.1f", key=f"tk_s_odds_to_{owner_id}")\n'
         '        if odds_min is not None and odds_max is not None and odds_min > odds_max:\n'
         '            st.error("Odds from must not be higher than Odds to.")\n'
         '            return\n'
         '        if odds_min is not None or odds_max is not None:\n'
         '            st.caption("Tickets saved without odds are not included when an odds range is set.")\n'),
        ("rows = _tk_search_rows(owner_id, result, ticket_types, horse_number, horses_in_race, distance, horse_text, venues)",
         "rows = _tk_search_rows(owner_id, result, ticket_types, horse_number, horses_in_race, distance, horse_text, venues, odds_min=odds_min, odds_max=odds_max)"),
        ('"Ticket": r["ticket_type"], "Numbers (horses)": r["picks"], "Bet (¥)": int(r["amount"]),',
         '"Ticket": r["ticket_type"], "Numbers (horses)": r["picks"],\n'
         '            "Odds": float(r["odds"]) if r.get("odds") is not None else None, "Bet (¥)": int(r["amount"]),'),
    ])
    helper = (HELPER.strip() + "\n\n\n")
    edits.append((text.starts[panel.lineno - 1], text.starts[panel.lineno - 1], text.out(helper)))
    current = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_tk_article_panel")
    tree.body[tree.body.index(current):tree.body.index(current)] = ast.parse(HELPER).body

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<odds-for-bet>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the bet log.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add odds to the Race Blog ticket log.")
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
        print("Odds for bets are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-odds-for-bet-{stamp}.bak")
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
    print("Restart Streamlit to apply the change. The odds column is added to the database automatically.")


if __name__ == "__main__":
    main()
