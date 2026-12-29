#!/usr/bin/env python3
# scripts/theme-change-and-filter-impl-blog.py
# Requires scripts/race-blog-impl.py.
# Race Blog: the result line ("Result: Lose · Bet ¥30,000 · Return ¥0 · Net -¥30,000 (-100%)") is now an emphasized
# colored card (green Win, red Lose, orange Win but lost money, grey Break even, blue not entered) with its own colors, so
# it reads the same in light and dark mode. The Articles list also gets a "Filter by bet result" box: choose any of
# Win, Lose, Win but lost money, Break even, Result not entered, No bet recorded (empty = all articles). It combines
# with the text and tag search and restarts from page 1 when changed.
# Run with Streamlit stopped: python scripts/theme-change-and-filter-impl-blog.py app.py   (a verified backup is made)
BT_NEW = r'''def _bt_show(post):
    bet, ret = _bt_int(post.get("bet_amount")), _bt_int(post.get("return_amount"))
    if bet is None and ret is None:
        return
    palette = {
        "Win": ("#dcfce7", "#166534", "#22c55e"),
        "Lose": ("#fee2e2", "#991b1b", "#ef4444"),
        "Win, but lost money": ("#ffedd5", "#9a3412", "#f97316"),
        "Break even (hit, no profit)": ("#e2e8f0", "#334155", "#64748b"),
    }
    result = _bt_result(bet, ret)
    if result is None:
        background, colour, accent = "#e0f2fe", "#075985", "#38bdf8"
        title = "Result not entered yet" if bet is not None else "Return recorded"
        detail = f"Bet {_bt_money(bet)}" if bet is not None else f"Return {_bt_money(ret)}"
    else:
        label, _, net = result
        background, colour, accent = palette[label]
        title = f"Result: {label}"
        roi = f" ({net / bet:+.0%})" if bet else ""
        detail = f"Bet {_bt_money(bet)} · Return {_bt_money(ret)} · Net {_bt_money(net, True)}{roi}"
    st.markdown(
        f'<div style="background:{background};color:{colour};border-left:6px solid {accent};border-radius:8px;'
        f'padding:10px 14px;margin:6px 0;line-height:1.5"><div style="font-size:1.25rem;font-weight:800">{title}</div>'
        f'<div style="font-size:0.95rem;font-weight:600">{detail}</div></div>',
        unsafe_allow_html=True,
    )


_BT_RESULT_CONDITIONS = {
    "Win": "(p.bet_amount IS NOT NULL AND p.return_amount IS NOT NULL AND p.return_amount > p.bet_amount)",
    "Lose": "(p.bet_amount IS NOT NULL AND p.return_amount = 0)",
    "Win, but lost money": "(p.bet_amount IS NOT NULL AND p.return_amount > 0 AND p.return_amount < p.bet_amount)",
    "Break even (hit, no profit)": "(p.bet_amount IS NOT NULL AND p.return_amount > 0 AND p.return_amount = p.bet_amount)",
    "Result not entered": "(p.bet_amount IS NOT NULL AND p.return_amount IS NULL)",
    "No bet recorded": "(p.bet_amount IS NULL)",
}


def _bt_filter_widget(owner_id):
    st.multiselect("Filter by bet result", list(_BT_RESULT_CONDITIONS), key=f"rbl_result_filter_{owner_id}",
                   placeholder="All articles",
                   help="Show only articles whose Win / Lose result matches. Leave empty to show every article.")


def _bt_filter_clauses(owner_id, clauses):
    selected = [name for name in (st.session_state.get(f"rbl_result_filter_{owner_id}") or []) if name in _BT_RESULT_CONDITIONS]
    if selected:
        _bt_ensure_columns()
        clauses.append("(" + " OR ".join(_BT_RESULT_CONDITIONS[name] for name in selected) + ")")'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("_bt_show", "_bt_save", "_bt_ensure_columns", "_rb_search", "_rbl_render", "_rf_db")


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
        raise ValueError("This app.py is missing: " + ", ".join(missing) + ". Run scripts/race-blog-impl.py first.")
    if "_bt_filter_widget" in functions:
        return source_text, False
    edits = []

    def rewrite(name, steps):
        node = functions[name]
        body = text.segment(node)
        for kind, a, b in steps:
            body = replace_once(body, a, b, name)
        start, end = text.span(node)
        edits.append((start, end, text.out(body)))
        parsed = ast.parse(body).body[0]
        parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed

    rewrite("_rb_search", [("replace", '    where = " AND ".join(clauses)\n', '    _bt_filter_clauses(owner_id, clauses)\n    where = " AND ".join(clauses)\n')])
    rewrite("_rbl_render", [
        ("replace", "                sorted(normalized_tags),\n            ],",
         "                sorted(normalized_tags),\n                sorted(st.session_state.get(f\"rbl_result_filter_{owner_id}\") or []),\n            ],"),
        ("replace", "    try:\n        normalized_tags = _rb_tags(tags)", "    _bt_filter_widget(owner_id)\n\n    try:\n        normalized_tags = _rb_tags(tags)"),
    ])
    show = functions["_bt_show"]
    if "unsafe_allow_html" in text.segment(show):
        raise ValueError("_bt_show was already changed.")
    start, end = text.span(show)
    edits.append((start, end, text.out(BT_NEW.strip())))
    tree.body[tree.body.index(show):tree.body.index(show) + 1] = ast.parse(BT_NEW).body

    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<theme-change-and-filter-impl-blog>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the race blog result update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Emphasize the Race Blog result and make it filterable.")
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
        print("The race blog result styling and filter are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-race-blog-result-filter-{stamp}.bak")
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
