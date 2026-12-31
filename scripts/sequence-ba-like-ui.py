#!/usr/bin/env python3
# scripts/sequence-ba-like-ui.py
# Search and filter checklist: a range slider ("sequence bar") under each From/To pair, kept in sync with the number boxes:
#   Odds (first and second filter), Horse Weight (first and second filter), Previous Weight.
# Drag a handle to set From or To; type in the boxes and the slider follows. Dragging a handle fully to an end means "no limit"
# on that side. Handles have an enlarged touch target and block page scrolling while dragged (iPad / touch), and work with the
# mouse on a PC. Disabled while "Use From value as To value" (Exact) is checked or the Previous Weight filter is off.
# Run with Streamlit stopped: python scripts/sequence-ba-like-ui.py app.py   (a verified backup is made)
RS_BLOCK = r'''# SEQUENCE_BAR_RANGE_SLIDERS_V1
_RS_SPECS = {
    "odds": {"min": 0.0, "max": 100.0, "step": 0.5, "format": "%.1f", "low_default": 0.0, "high_default": 999.9},
    "weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "low_default": 0.0, "high_default": 999.9},
    "previous_weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "low_default": None, "high_default": None},
}

_RS_CSS = """<style>
[class*="st-key-rs_wrap_"] { padding: 4px 18px 10px; }
[class*="st-key-rs_wrap_"] [role="slider"] {
    touch-action: none !important;
    -webkit-user-select: none; user-select: none;
    cursor: grab;
    box-shadow: 0 0 0 6px rgba(37, 99, 235, 0.28), 0 1px 4px rgba(0, 0, 0, 0.5) !important;
}
[class*="st-key-rs_wrap_"] [role="slider"]::after {
    content: ""; position: absolute; top: -18px; right: -18px; bottom: -18px; left: -18px;
}
[class*="st-key-rs_wrap_"] [data-baseweb="slider"] { touch-action: pan-y; padding-top: 6px; padding-bottom: 6px; }
@media (pointer: coarse) {
    [class*="st-key-rs_wrap_"] [role="slider"] { box-shadow: 0 0 0 9px rgba(37, 99, 235, 0.30), 0 1px 4px rgba(0, 0, 0, 0.5) !important; }
    [class*="st-key-rs_wrap_"] [role="slider"]::after { top: -26px; right: -26px; bottom: -26px; left: -26px; }
    [class*="st-key-rs_wrap_"] { padding: 10px 24px 16px; }
}
</style>"""


def _rs_position(spec, number, side):
    if number is None:
        return spec["min"] if side == "low" else spec["max"]
    try:
        return max(spec["min"], min(spec["max"], float(number)))
    except (TypeError, ValueError):
        return spec["min"] if side == "low" else spec["max"]


def _rs_slider_changed(widget_key, base, from_key, to_key, kind):
    spec = _RS_SPECS[kind]
    new = st.session_state.get(widget_key)
    if not new or len(new) != 2:
        return
    low, high = float(new[0]), float(new[1])
    previous = st.session_state.get(base + "_prev") or (None, None)
    if low != previous[0]:
        st.session_state[from_key] = spec["low_default"] if low <= spec["min"] else round(low, 1)
    if high != previous[1]:
        st.session_state[to_key] = spec["high_default"] if high >= spec["max"] else round(high, 1)
    st.session_state[base + "_numbers"] = (st.session_state.get(from_key), st.session_state.get(to_key))


def _rs_range_slider(owner_id, label, from_key, to_key, kind, disabled=False, exact_name=None):
    import re
    spec = _RS_SPECS[kind]
    base = "rs_" + re.sub(r"[^0-9A-Za-z]+", "_", str(from_key))
    numbers = (st.session_state.get(from_key), st.session_state.get(to_key))
    if st.session_state.get(base + "_numbers") != numbers:
        st.session_state[base + "_numbers"] = numbers
        st.session_state[base + "_version"] = st.session_state.get(base + "_version", 0) + 1
    low = _rs_position(spec, numbers[0], "low")
    high = _rs_position(spec, numbers[1], "high")
    low = min(low, high)
    exact = bool(exact_name) and bool(_bd_exact_checked(owner_id, exact_name))
    widget_key = f"{base}_{st.session_state[base + '_version']}"
    with st.container(key="rs_wrap_" + base[3:]):
        st.markdown(_RS_CSS, unsafe_allow_html=True)
        value = st.slider(label, min_value=spec["min"], max_value=spec["max"], value=(low, high), step=spec["step"],
                          format=spec["format"], key=widget_key, disabled=bool(disabled) or exact,
                          on_change=_rs_slider_changed, args=(widget_key, base, from_key, to_key, kind),
                          help="Drag a handle to set the From and To boxes. Drag a handle fully to an end for no limit "
                               "on that side. Type exact values in the boxes above. Disabled while Exact is checked.")
        st.session_state[base + "_prev"] = (float(value[0]), float(value[1]))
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
    for name in ("render_checklist_review_page", "render_second_filter_section", "_pw_review_filter_controls", "main",
                 "_review_stable_numeric_filter_input", "_bd_exact_checked"):
        if name not in functions:
            raise ValueError(f"{name} was not found. This app.py does not have the expected Checklist Review filters.")
    if "_rs_range_slider" in functions:
        return source_text, False
    plan = (
        ("render_checklist_review_page", "filter_odds_to",
         "_rs_range_slider(owner_id, 'Odds range slider', saved_filter_key(owner_id, 'odds_from'), saved_filter_key(owner_id, 'odds_to'), 'odds')"),
        ("render_checklist_review_page", "filter_weight_to",
         "_rs_range_slider(owner_id, 'Horse Weight range slider (kg)', saved_filter_key(owner_id, 'weight_from'), saved_filter_key(owner_id, 'weight_to'), 'weight', exact_name='first_weight')"),
        ("render_second_filter_section", "second_filter_odds_to",
         "_rs_range_slider(owner_id, 'Second Filter Odds range slider', second_filter_key(owner_id, 'odds_from'), second_filter_key(owner_id, 'odds_to'), 'odds')"),
        ("render_second_filter_section", "second_filter_weight_to",
         "_rs_range_slider(owner_id, 'Second Filter Horse Weight range slider (kg)', second_filter_key(owner_id, 'weight_from'), second_filter_key(owner_id, 'weight_to'), 'weight', exact_name='second_weight')"),
    )
    edits = []
    for function_name, target, call in plan:
        function = functions[function_name]
        parents = {c: p for p in ast.walk(function) for c in ast.iter_child_nodes(p)}
        assigns = [n for n in ast.walk(function) if isinstance(n, ast.Assign) and len(n.targets) == 1
                   and isinstance(n.targets[0], ast.Name) and n.targets[0].id == target]
        if not assigns:
            raise ValueError(f"The {target} input was not found in {function_name}.")
        anchor = max(assigns, key=lambda n: n.lineno)
        eol = text.eol(anchor.end_lineno)
        prefix = "" if text.lines[anchor.end_lineno - 1].endswith(("\n", "\r")) else eol
        position = text.line_end(anchor)
        edits.append((position, position, prefix + text.indent(anchor.lineno) + call + eol))
        items = containing_list(parents[anchor], anchor)
        items.insert(items.index(anchor) + 1, ast.parse(call).body[0])

    pw = functions["_pw_review_filter_controls"]
    last = pw.body[-1]
    pw_call = ('_rs_range_slider(owner_id, "Previous Weight range slider (kg)", state["from"][0], state["to"][0], '
               '"previous_weight", disabled=not enable, exact_name="previous_weight")')
    eol = text.eol(last.end_lineno)
    prefix = "" if text.lines[last.end_lineno - 1].endswith(("\n", "\r")) else eol
    position = text.line_end(last)
    edits.append((position, position, prefix + text.indent(last.lineno) + pw_call + eol))
    pw.body.append(ast.parse(pw_call).body[0])

    main = functions["main"]
    edits.append((text.starts[main.lineno - 1], text.starts[main.lineno - 1], text.out(RS_BLOCK.strip() + "\n\n\n")))
    tree.body[tree.body.index(main):tree.body.index(main)] = ast.parse(RS_BLOCK).body

    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<sequence-ba-like-ui>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the range slider update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add touch-friendly range sliders to the Checklist Review odds and weight filters.")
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
        print("The range sliders are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-range-sliders-{stamp}.bak")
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
