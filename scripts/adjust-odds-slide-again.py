#!/usr/bin/env python3
# scripts/adjust-odds-slide-again.py
# Requires scripts/sequence-ba-like-ui.py (scripts/adjust-odds-slide.py is replaced by this).
# Odds range slider: back to a default 0-100 scale so values such as 5 to 7 are easy to set, plus an "Extend slider to 300"
# checkbox above it for odds up to 300. The extension turns itself on when the From/To boxes hold a limit above 100.
# Dragging a handle fully to the end of the current scale still means "no limit". Number boxes accept any value.
# Run with Streamlit stopped: python scripts/adjust-odds-slide-again.py app.py   (a verified backup is made)
NEW_CODE = r'''_RS_SPECS = {
    "odds": {"min": 0.0, "max": 100.0, "wide_max": 300.0, "step": 0.5, "format": "%.1f", "low_default": 0.0, "high_default": 999.9},
    "weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "low_default": 0.0, "high_default": 999.9},
    "previous_weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "low_default": None, "high_default": None},
}


def _rs_slider_changed(widget_key, base, from_key, to_key, kind, maximum):
    spec = _RS_SPECS[kind]
    new = st.session_state.get(widget_key)
    if not new or len(new) != 2:
        return
    low, high = float(new[0]), float(new[1])
    previous = st.session_state.get(base + "_prev") or (None, None)
    if low != previous[0]:
        st.session_state[from_key] = spec["low_default"] if low <= spec["min"] else round(low, 1)
    if high != previous[1]:
        st.session_state[to_key] = spec["high_default"] if high >= maximum else round(high, 1)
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
        low = _rs_position(spec, numbers[0], "low")
        high = _rs_position(spec, numbers[1], "high")
        low = min(low, high)
        widget_key = f"{base}_{st.session_state[base + '_version']}_{int(spec['max'])}"
        value = st.slider(label, min_value=spec["min"], max_value=spec["max"], value=(low, high), step=spec["step"],
                          format=spec["format"], key=widget_key, disabled=bool(disabled) or exact,
                          on_change=_rs_slider_changed, args=(widget_key, base, from_key, to_key, kind, spec["max"]),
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
    if "_rs_range_slider" not in functions or "_rs_slider_changed" not in functions:
        raise ValueError("Run scripts/sequence-ba-like-ui.py first.")
    specs = next((n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_RS_SPECS" for t in n.targets)), None)
    if specs is None:
        raise ValueError("_RS_SPECS was not found. Run scripts/sequence-ba-like-ui.py first.")
    if "wide_max" in text.segment(specs):
        return source_text, False
    new_nodes = {n.name if isinstance(n, ast.FunctionDef) else "_RS_SPECS": n for n in ast.parse(NEW_CODE).body}
    old_nodes = {"_RS_SPECS": specs, "_rs_slider_changed": functions["_rs_slider_changed"], "_rs_range_slider": functions["_rs_range_slider"]}
    sources = {}
    for name, node in new_nodes.items():
        sources[name] = ast.get_source_segment(NEW_CODE, node)
    edits = []
    for name, node in old_nodes.items():
        start, end = text.span(node)
        edits.append((start, end, text.out(sources[name] + "\n")))
        tree.body[tree.body.index(node)] = new_nodes[name]
    updated = source_text
    for start, end, new in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        updated = updated[:start] + new + updated[end:]
    compile(updated, "<adjust-odds-slide-again>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the range slider code.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Odds slider: default 0-100 with an option to extend to 300.")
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
        print("The odds slider extension is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-odds-slider-again-{stamp}.bak")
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
