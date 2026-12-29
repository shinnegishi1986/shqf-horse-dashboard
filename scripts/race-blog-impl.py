#!/usr/bin/env python3
# scripts/race-blog-impl.py
# Race Blog: each article can record the amount you bet and the return you received (both in yen, both optional).
# The article card shows the result calculated from them:
#   return 0                     -> Lose
#   0 < return < bet             -> Win, but lost money
#   return = bet                 -> Break even (hit, no profit)
#   return > bet                 -> Win
# plus Bet, Return, Net (return minus bet) and the percentage gain or loss. Works when writing a new article and when
# editing an existing one. If only the bet is entered, the card says the result is not entered yet.
# Run with Streamlit stopped: python scripts/race-blog-impl.py app.py   (a verified backup is made)
BT_BLOCK = r'''# RACE_BLOG_BETS_V1
def _bt_ensure_columns():
    conn = _rf_db()
    try:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(rf_blog_posts)")}
        for name in ("bet_amount", "return_amount"):
            if name not in columns:
                conn.execute(f"ALTER TABLE rf_blog_posts ADD COLUMN {name} INTEGER")
        conn.commit()
    finally:
        conn.close()


def _bt_int(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def _bt_save(function, bet, ret, *args, **kwargs):
    saved_id = function(*args, **kwargs)
    try:
        _bt_ensure_columns()
        owner_id = args[0] if args else kwargs.get("owner_id")
        conn = _rf_db()
        try:
            with conn:
                conn.execute("UPDATE rf_blog_posts SET bet_amount = ?, return_amount = ? WHERE owner_id = ? AND id = ?",
                             (_bt_int(bet), _bt_int(ret), owner_id, saved_id))
        finally:
            conn.close()
    except Exception as error:
        st.warning(f"The article was saved, but the bet amounts could not be saved: {error}")
    return saved_id


def _bt_result(bet, ret):
    if bet is None or ret is None:
        return None
    if ret == 0:
        label, colour = "Lose", "red"
    elif ret > bet:
        label, colour = "Win", "green"
    elif ret == bet:
        label, colour = "Break even (hit, no profit)", "gray"
    else:
        label, colour = "Win, but lost money", "orange"
    return label, colour, ret - bet


def _bt_money(value, signed=False):
    sign = "+" if signed and value > 0 else ("-" if value < 0 else "")
    return f"{sign}¥{abs(value):,}"


def _bt_show(post):
    bet, ret = _bt_int(post.get("bet_amount")), _bt_int(post.get("return_amount"))
    if bet is None and ret is None:
        return
    result = _bt_result(bet, ret)
    if result is None:
        if bet is not None:
            st.markdown(f"**Bet:** {_bt_money(bet)} · result not entered yet")
        else:
            st.markdown(f"**Return:** {_bt_money(ret)}")
        return
    label, colour, net = result
    roi = f" ({net / bet:+.0%})" if bet else ""
    st.markdown(f"**Result:** :{colour}[**{label}**] · Bet {_bt_money(bet)} · Return {_bt_money(ret)} · "
                f"Net {_bt_money(net, True)}{roi}")
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("_rb_page", "_rb_edit_article", "_rbl_render", "_rb_save", "_rf_db", "_rf_rows")
CREATE_INPUTS = (
    'bet_amount = st.number_input("Bet amount (¥) — optional", min_value=0, max_value=1000000000, value=None, step=100, key=prefix + "_bet")',
    'return_amount = st.number_input("Return received (¥) — total paid back, 0 if you lost", min_value=0, max_value=1000000000, value=None, step=100, key=prefix + "_return")',
    'st.caption("The result (Win, Lose, or Win but lost money) is calculated from these two amounts after you save.")',
)
EDIT_INPUTS = (
    'edit_bet_amount = st.number_input("Bet amount (¥) — optional", min_value=0, max_value=1000000000, value=_bt_int(post.get("bet_amount")), step=100, key=prefix + "_bet")',
    'edit_return_amount = st.number_input("Return received (¥) — total paid back, 0 if you lost", min_value=0, max_value=1000000000, value=_bt_int(post.get("return_amount")), step=100, key=prefix + "_return")',
)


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
        raise ValueError("This app.py is missing: " + ", ".join(missing) + ". Install the race blog scripts first.")
    if "_bt_save" in functions:
        return source_text, False
    edits = []

    def rewrite(name, steps):
        node = functions[name]
        body = text.segment(node)
        for kind, a, b in steps:
            body = replace_once(body, a, b, name) if kind == "replace" else before_line(body, a, b, name)
        start, end = text.span(node)
        edits.append((start, end, text.out(body)))
        parsed = ast.parse(body).body[0]
        parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed

    rewrite("_rb_page", [
        ("before", "uploads = st.file_uploader('Images", CREATE_INPUTS),
        ("replace", "post_id = _rb_save(owner_id, template_id, title, body, tags, uploads)",
         "post_id = _bt_save(_rb_save, bet_amount, return_amount, owner_id, template_id, title, body, tags, uploads)"),
    ])
    rewrite("_rb_edit_article", [
        ("before", "removals = st.multiselect(", EDIT_INPUTS),
        ("replace", "_rb_save(\n                owner_id,",
         "_bt_save(\n                _rb_save,\n                edit_bet_amount,\n                edit_return_amount,\n                owner_id,"),
    ])
    rewrite("_rbl_render", [("before", 'body = post.get("body") or ""', ("_bt_show(post)",))])

    page = functions["_rb_page"]
    edits.append((text.starts[page.lineno - 1], text.starts[page.lineno - 1], text.out(BT_BLOCK.strip() + "\n\n\n")))
    current = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_rb_page")
    tree.body[tree.body.index(current):tree.body.index(current)] = ast.parse(BT_BLOCK).body

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<race-blog-impl>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the race blog update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add bet amount, return and win/lose result to Race Blog articles.")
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
        print("The race blog bet fields are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-race-blog-bets-{stamp}.bak")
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
    print("Restart Streamlit to apply the change. The two new columns are added to the database on the first save.")


if __name__ == "__main__":
    main()
