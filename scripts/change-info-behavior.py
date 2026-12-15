#!/usr/bin/env python3
# scripts/change-info-behavior.py
#
# Requires scripts/update-timeline-for-ipad.py.
# Condition timelines by distance and by venue: the always-visible "Tap a dot to see its details" panel is removed.
# Nothing takes space under the chart now; tapping (or clicking) a dot opens a small popup next to it, and the
# popup closes with its x button or by tapping anywhere else. The chart frame no longer reserves extra height.
#
# Stop Streamlit before running: python scripts/change-info-behavior.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
POPUP_PAGE = r'''# TIMELINE_POPUP_DETAILS_V1
def _ct_touch_page(heading, legend, svg):
    from html import escape
    script = (
        "(function(){var panel=document.getElementById('info');var body=document.getElementById('info-body');"
        "var close=document.getElementById('info-close');var svg=document.querySelector('svg');var ring=null;"
        "function hide(){if(ring){ring.remove();ring=null;}panel.style.display='none';}"
        "function place(el){var r=el.getBoundingClientRect();var w=panel.offsetWidth||250;var h=panel.offsetHeight||190;"
        "var vw=window.innerWidth||document.documentElement.clientWidth||600;var vh=window.innerHeight||document.documentElement.clientHeight||400;"
        "var left=Math.min(Math.max(4,r.left+r.width/2-w/2),Math.max(4,vw-w-4));"
        "var top=r.bottom+8;if(top+h>vh-4){top=r.top-h-8;}top=Math.min(Math.max(4,top),Math.max(4,vh-h-4));"
        "panel.style.left=left+'px';panel.style.top=top+'px';}"
        "function show(el){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(ring){ring.remove();}"
        "ring=document.createElementNS('http://www.w3.org/2000/svg','circle');"
        "ring.setAttribute('cx',el.getAttribute('cx'));ring.setAttribute('cy',el.getAttribute('cy'));ring.setAttribute('r','9');"
        "ring.setAttribute('fill','none');ring.setAttribute('stroke','#fbbf24');ring.setAttribute('stroke-width','2.5');"
        "ring.setAttribute('pointer-events','none');svg.appendChild(ring);"
        "body.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);body.appendChild(row);});"
        "panel.style.display='block';place(el);}"
        "document.addEventListener('click',function(event){var target=event.target;"
        "if(target&&target.classList&&target.classList.contains('hit')){show(target);}"
        "else if(target===close){hide();}"
        "else if(!(panel.contains&&panel.contains(target))){hide();}});"
        "})();"
    )
    style = (
        "body{margin:0;padding:8px;background:#111827;color:#f8fafc;font-family:-apple-system,Segoe UI,sans-serif}"
        ".hit{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        "#info{display:none;position:fixed;z-index:10;width:240px;max-width:calc(100vw - 8px);box-sizing:border-box;"
        "padding:8px 28px 8px 10px;border:1px solid #64748b;border-radius:10px;background:#1e293b;"
        "box-shadow:0 6px 18px rgba(0,0,0,.55);font-size:13px;line-height:1.4;color:#cbd5e1}"
        "#info-close{position:absolute;top:2px;right:4px;width:26px;height:26px;border:0;background:transparent;"
        "color:#94a3b8;font-size:20px;line-height:26px;cursor:pointer;padding:0}"
        ".row{display:flex;gap:8px}.key{min-width:58px;color:#94a3b8}.value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>"
            f'<div style="font-weight:700;margin-bottom:4px">{escape(heading)}</div>{legend}{svg}'
            f'<div id="info" role="dialog" aria-live="polite"><button id="info-close" type="button" aria-label="Close">&times;</button>'
            f'<div id="info-body"></div></div><script>{script}</script></body></html>')
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import textwrap


class Source:
    def __init__(self, text):
        self.text = text
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+", text)
        self.starts, position = [], 0
        for line in self.lines:
            self.starts.append(position)
            position += len(line)

    def line_start(self, node):
        return self.starts[node.lineno - 1]

    def line_end(self, node):
        return self.starts[node.end_lineno - 1] + len(self.lines[node.end_lineno - 1])

    def text_of(self, text, gap):
        return text.strip().replace("\n", self.newline) + self.newline * gap


def patch_source(source_text):
    source = Source(source_text)
    tree = ast.parse(source_text)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    needed = ("_ct_render", "_ct_render_venue", "_ct_touch_page", "main")
    if any(name not in functions for name in needed):
        raise ValueError("Run scripts/update-timeline-for-ipad.py first.")
    old_page = functions["_ct_touch_page"]
    if "info-body" in ast.get_source_segment(source_text, old_page):
        return source_text, False
    edits = []
    edits.append((source.line_start(old_page), source.line_end(old_page), source.text_of(POPUP_PAGE, 2)))
    tree.body[tree.body.index(old_page):tree.body.index(old_page) + 1] = ast.parse(POPUP_PAGE).body
    for name in ("_ct_render", "_ct_render_venue"):
        old = functions[name]
        segment = "".join(source.lines[old.lineno - 1:old.end_lineno])
        if segment.count("int(height + 90 + 170)") != 1:
            raise ValueError(f"{name} was not recognized.")
        segment = segment.replace("int(height + 90 + 170)", "int(max(height + 90, 300))")
        edits.append((source.line_start(old), source.line_end(old), segment))
        tree.body[tree.body.index(old)] = ast.parse(textwrap.dedent(segment.replace("\r\n", "\n"))).body[0]
    updated = source_text
    for start, end, text in sorted(edits, key=lambda e: e[0], reverse=True):
        updated = updated[:start] + text + updated[end:]
    compile(updated, "<change-info-behavior>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the popup update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Show timeline dot details in a popup instead of a permanent panel.")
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
        print("The popup behavior is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-info-behavior-{stamp}.bak")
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
