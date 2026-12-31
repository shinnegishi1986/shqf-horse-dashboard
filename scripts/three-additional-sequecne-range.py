#!/usr/bin/env python3
# scripts/three-additional-sequecne-range.py
# Requires scripts/sequence-ba-like-ui.py (and scripts/adjust-odds-slide-again.py).
# Search and filter checklist: touch-friendly range sliders, kept in sync with the number boxes, for
#   * Days Since Last Race (first and second filter)  - scales 0-120 / 0-365 / 0-1000
#   * Days Since Horse Birthday (shared)               - scales 0-2000 / 0-3650 / 0-36500
#   * Prize (first and second filter)                  - scales 10M / 100M / 500M / 2B yen
# A "Slider scale" choice above each slider keeps small ranges easy to set; the scale grows by itself when a typed value does not
# fit. Dragging a handle fully to an end means no limit. Prize From/To boxes and the default "no limit" now go up to 2,000,000,000.
# Run with Streamlit stopped: python scripts/three-additional-sequecne-range.py app.py   (a verified backup is made)
NEW_CODE = r'''_RS_SPECS = {
    "odds": {"min": 0.0, "max": 100.0, "wide_max": 300.0, "step": 0.5, "format": "%.1f", "digits": 1, "low_default": 0.0, "high_default": 999.9},
    "weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "digits": 1, "low_default": 0.0, "high_default": 999.9},
    "previous_weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "digits": 1, "low_default": None, "high_default": None},
    "interval_days": {"min": 0, "scales": [(120, 1), (365, 1), (1000, 5)], "integer": True, "format": "%d",
                      "low_default": 0, "high_default": 9999, "caption": "days"},
    "birthday_days": {"min": 0, "scales": [(2000, 5), (3650, 10), (36500, 100)], "integer": True, "format": "%d",
                      "low_default": None, "high_default": None, "caption": "days"},
    "prize": {"min": 0.0, "scales": [(10000000.0, 10000.0), (100000000.0, 100000.0), (500000000.0, 500000.0),
                                     (2000000000.0, 2000000.0)], "format": "%.0f", "digits": 0,
              "low_default": 0.0, "high_default": 2000000000.0, "caption": "yen"},
}


def _rs_cast(spec, value):
    return int(round(value)) if spec.get("integer") else float(value)


def _rs_position(spec, number, side):
    fallback = spec["min"] if side == "low" else spec["max"]
    if number is None:
        return _rs_cast(spec, fallback)
    try:
        return _rs_cast(spec, max(spec["min"], min(spec["max"], float(number))))
    except (TypeError, ValueError):
        return _rs_cast(spec, fallback)


def _rs_scale_label(kind, value):
    if _RS_SPECS[kind].get("caption") == "yen":
        return f"¥{value / 1000000000:g}B" if value >= 1000000000 else f"¥{value / 1000000:g}M"
    return f"0–{value:,}"


def _rs_needed_max(spec, numbers):
    needed = spec["min"]
    low, high = numbers
    if low is not None and low > (spec["low_default"] if spec["low_default"] is not None else spec["min"]):
        needed = max(needed, float(low))
    if high is not None and (spec["high_default"] is None or high < spec["high_default"]):
        needed = max(needed, float(high))
    return needed


def _rs_slider_changed(widget_key, base, from_key, to_key, kind, maximum):
    spec = _RS_SPECS[kind]
    new = st.session_state.get(widget_key)
    if not new or len(new) != 2:
        return
    low, high = float(new[0]), float(new[1])
    previous = st.session_state.get(base + "_prev") or (None, None)

    def number(value):
        return int(round(value)) if spec.get("integer") else round(value, spec.get("digits", 1))

    if low != previous[0]:
        st.session_state[from_key] = spec["low_default"] if low <= spec["min"] else number(low)
    if high != previous[1]:
        st.session_state[to_key] = spec["high_default"] if high >= maximum else number(high)
    st.session_state[base + "_numbers"] = (st.session_state.get(from_key), st.session_state.get(to_key))


def _rs_range_slider(owner_id, label, from_key, to_key, kind, disabled=False, exact_name=None):
    import re
    spec = dict(_RS_SPECS[kind])
    base = "rs_" + re.sub(r"[^0-9A-Za-z]+", "_", str(from_key))
    numbers = (st.session_state.get(from_key), st.session_state.get(to_key))
    changed = st.session_state.get(base + "_numbers") != numbers
    if changed:
        st.session_state[base + "_numbers"] = numbers
        st.session_state[base + "_version"] = st.session_state.get(base + "_version", 0) + 1
    exact = bool(exact_name) and bool(_bd_exact_checked(owner_id, exact_name))
    with st.container(key="rs_wrap_" + base[3:]):
        st.markdown(_RS_CSS, unsafe_allow_html=True)
        if spec.get("wide_max"):
            wide_key = base + "_wide"
            beyond = any(isinstance(v, (int, float)) and spec["max"] < v < 900 for v in numbers)
            if wide_key not in st.session_state or (changed and beyond):
                st.session_state[wide_key] = beyond
            if st.checkbox(f"Extend slider to {spec['wide_max']:g}", key=wide_key,
                           help=f"Off: the slider covers 0 to {spec['max']:g} for easier fine adjustment. "
                                f"On: it covers 0 to {spec['wide_max']:g}."):
                spec["max"] = spec["wide_max"]
        elif spec.get("scales"):
            scale_key = base + "_scale"
            maxima = [item[0] for item in spec["scales"]]
            needed = _rs_needed_max(spec, numbers)
            fitting = next((m for m in maxima if m >= needed), maxima[-1])
            current = st.session_state.get(scale_key)
            if current not in maxima or (changed and current < fitting):
                st.session_state[scale_key] = fitting
            chosen = st.radio("Slider scale", maxima, key=scale_key, horizontal=True,
                              format_func=lambda value: _rs_scale_label(kind, value),
                              help="A smaller scale makes small ranges easier to set by dragging.")
            spec["max"] = chosen
            spec["step"] = dict(spec["scales"])[chosen]
        low = min(_rs_position(spec, numbers[0], "low"), _rs_position(spec, numbers[1], "high"))
        high = _rs_position(spec, numbers[1], "high")
        widget_key = f"{base}_{st.session_state[base + '_version']}_{int(spec['max'])}"
        value = st.slider(label, min_value=spec["min"], max_value=spec["max"], value=(low, high), step=spec["step"],
                          format=spec["format"], key=widget_key, disabled=bool(disabled) or exact,
                          on_change=_rs_slider_changed, args=(widget_key, base, from_key, to_key, kind, spec["max"]),
                          help="Drag a handle to set the From and To boxes. Drag a handle fully to an end for no limit "
                               "on that side. Type exact values in the boxes above. Disabled while Exact is checked.")
        st.session_state[base + "_prev"] = (float(value[0]), float(value[1]))
        kind_caption = spec.get("caption")
        if kind_caption:
            prefix = "¥" if kind_caption == "yen" else ""
            unit = " days" if kind_caption == "days" else ""
            start = "no minimum" if value[0] <= spec["min"] else f"{prefix}{value[0]:,.0f}{unit}"
            end = "no maximum" if value[1] >= spec["max"] else f"{prefix}{value[1]:,.0f}{unit}"
            st.caption(f"Slider range: {start} to {end}")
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


def _text_span(self, node):
    return self.starts[node.lineno - 1], self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])


def _text_segment(self, node):
    start, end = _text_span(self, node)
    return self.source[start:end].replace("\r\n", "\n")


Text.span = _text_span
Text.segment = _text_segment


def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError(f"{label}: the expected code was not found exactly once. The app may differ from the expected version.")
    return text.replace(old, new, 1)


PRIZE_REPLACEMENTS = (
    ("render_checklist_review_page", "'From Prize (¥)', min_value=0.0, max_value=1000000000.0", "'From Prize (¥)', min_value=0.0, max_value=2000000000.0"),
    ("render_checklist_review_page", "'To Prize (¥)', min_value=0.0, max_value=1000000000.0", "'To Prize (¥)', min_value=0.0, max_value=2000000000.0"),
    ("render_second_filter_section", "'Second Filter From Prize (¥)', min_value=0.0, max_value=1000000000.0", "'Second Filter From Prize (¥)', min_value=0.0, max_value=2000000000.0"),
    ("render_second_filter_section", "'Second Filter To Prize (¥)', min_value=0.0, max_value=1000000000.0", "'Second Filter To Prize (¥)', min_value=0.0, max_value=2000000000.0"),
    ("get_filter_defaults", "'prize_to': 1000000000.0", "'prize_to': 2000000000.0"),
    ("collect_current_filter_data", "get_value('prize_to', 1000000000.0)", "get_value('prize_to', 2000000000.0)"),
    ("apply_saved_filter_to_session", "float(filter_data.get('prize_to', 1000000000.0) or 1000000000.0)",
     "float(filter_data.get('prize_to', 2000000000.0) or 2000000000.0)"),
)

INSERTIONS = (
    ("render_checklist_review_page", "filter_interval_days_to",
     "_rs_range_slider(owner_id, 'Days Since Last Race range slider', saved_filter_key(owner_id, 'interval_days_from'), saved_filter_key(owner_id, 'interval_days_to'), 'interval_days', disabled=not st.session_state.get(saved_filter_key(owner_id, 'enable_interval_days_filter'), False))"),
    ("render_checklist_review_page", "filter_prize_to",
     "_rs_range_slider(owner_id, 'Prize range slider (¥)', saved_filter_key(owner_id, 'prize_from'), saved_filter_key(owner_id, 'prize_to'), 'prize')"),
    ("render_second_filter_section", "second_filter_interval_days_to",
     "_rs_range_slider(owner_id, 'Second Filter Days Since Last Race range slider', second_filter_key(owner_id, 'interval_days_from'), second_filter_key(owner_id, 'interval_days_to'), 'interval_days', disabled=not st.session_state.get(second_filter_key(owner_id, 'enable_interval_days_filter'), False))"),
    ("render_second_filter_section", "second_filter_prize_to",
     "_rs_range_slider(owner_id, 'Second Filter Prize range slider (¥)', second_filter_key(owner_id, 'prize_from'), second_filter_key(owner_id, 'prize_to'), 'prize')"),
)
BIRTHDAY_CALL = "_rs_range_slider(owner_id, 'Days Since Birthday range slider', state['from'][0], state['to'][0], 'birthday_days', exact_name='birthday_days')"


def stage_a(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    needed = ("_rs_range_slider", "_rs_slider_changed", "_rs_position", "render_checklist_review_page",
              "render_second_filter_section", "get_filter_defaults", "collect_current_filter_data",
              "apply_saved_filter_to_session", "_bd_review_filter_controls")
    missing = [name for name in needed if name not in functions]
    if missing:
        raise ValueError("Run scripts/sequence-ba-like-ui.py (and scripts/adjust-odds-slide-again.py) first. Missing: " + ", ".join(missing))
    specs = next((n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_RS_SPECS" for t in n.targets)), None)
    if specs is None:
        raise ValueError("_RS_SPECS was not found.")
    new_nodes = {}
    for node in ast.parse(NEW_CODE).body:
        new_nodes["_RS_SPECS" if isinstance(node, ast.Assign) else node.name] = node
    old_nodes = {"_RS_SPECS": specs}
    for name in ("_rs_position", "_rs_slider_changed", "_rs_range_slider"):
        old_nodes[name] = functions[name]
    edits = []
    for name, node in old_nodes.items():
        start, end = text.span(node)
        edits.append((start, end, text.out(ast.get_source_segment(NEW_CODE, new_nodes[name]) + "\n")))
        tree.body[tree.body.index(node)] = new_nodes[name]
    helper_names = ("_rs_cast", "_rs_scale_label", "_rs_needed_max")
    anchor = old_nodes["_rs_position"]
    helpers = [n for n in ast.parse(NEW_CODE).body if isinstance(n, ast.FunctionDef) and n.name in helper_names]
    helper_text = "".join(ast.get_source_segment(NEW_CODE, n) + "\n\n\n" for n in helpers)
    start = text.starts[anchor.lineno - 1]
    edits.append((start, start, text.out(helper_text)))
    index = tree.body.index(new_nodes["_rs_position"])
    tree.body[index:index] = helpers
    grouped = {}
    for function_name, old, new in PRIZE_REPLACEMENTS:
        grouped.setdefault(function_name, []).append((old, new))
    for function_name, pairs in grouped.items():
        node = functions[function_name]
        body = text.segment(node)
        for old, new in pairs:
            body = replace_once(body, old, new, function_name)
        s, e = text.span(node)
        edits.append((s, e, text.out(body)))
        parsed = ast.parse(body).body[0]
        parsed.decorator_list = node.decorator_list
        tree.body[tree.body.index(node)] = parsed
    ordered = sorted(edits, key=lambda e: (e[0], e[1]))
    for left, right in zip(ordered, ordered[1:]):
        if right[0] < left[1]:
            raise ValueError("Overlapping source edits.")
    updated = source_text
    for start, end, new in reversed(ordered):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<stage-a>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the range slider and prize limit code.")
    return updated


def stage_b(source_text):
    text = Text(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    edits = []
    for function_name, target, call in INSERTIONS:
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
    birthday = functions["_bd_review_filter_controls"]
    anchors = [n for n in birthday.body if ast.get_source_segment(source_text, n) == 'st.session_state[state["exact"][1]] = exact']
    if len(anchors) != 1:
        raise ValueError("The days-since-birthday filter was not recognized.")
    anchor = anchors[0]
    eol = text.eol(anchor.end_lineno)
    position = text.line_end(anchor)
    edits.append((position, position, text.indent(anchor.lineno) + BIRTHDAY_CALL + eol))
    birthday.body.insert(birthday.body.index(anchor) + 1, ast.parse(BIRTHDAY_CALL).body[0])
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<stage-b>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the range slider update.")
    return updated


def patch_source(source_text):
    tree = ast.parse(source_text)
    specs = next((n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_RS_SPECS" for t in n.targets)), None)
    if specs is not None and '"prize"' in ast.get_source_segment(source_text, specs):
        return source_text, False
    return stage_b(stage_a(source_text)), True


def main():
    parser = argparse.ArgumentParser(description="Add range sliders for days since last race, days since birthday and prize.")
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
        print("The three additional range sliders are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-three-sliders-{stamp}.bak")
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
