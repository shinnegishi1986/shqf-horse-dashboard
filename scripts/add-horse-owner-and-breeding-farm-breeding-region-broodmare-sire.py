#!/usr/bin/env python3
# scripts/add-horse-owner-and-breeding-farm-breeding-region-broodmare-sire.py
# Requires scripts/add-tooltip-information-for-stacked-bar.py.
# Checklist Review dominance charts: adds Horse Owner, Breeding Farm, Breeding Region and Broodmare Sire stacked bars after
# the Stallion chart. Same scope, top-20 + Other grouping, "(No ... selected)" category, tap/hover tooltips and tooltip
# statistics as the existing four charts.
# Run with Streamlit stopped: python scripts/add-horse-owner-and-breeding-farm-breeding-region-broodmare-sire.py app.py
EXTRA = r'''    for title, prefix, noun in (
        ('Horse Owner Count', 'horse_owner', 'horse owner'),
        ('Breeding Farm Count', 'breeding_farm', 'breeding farm'),
        ('Breeding Region Count', 'breeding_region', 'breeding region'),
        ('Broodmare Sire Count', 'broodmare_sire', 'broodmare sire'),
    ):
        extra_counts = Counter()
        extra_labels = {}
        extra_members = {}
        for entry in records:
            extra_id = entry.get(prefix + '_id')
            extra_name = clean_text(entry.get(prefix + '_name'))
            if extra_id is not None:
                extra_key = ('id', extra_id)
                extra_label = extra_name or f'{noun.title()} #{extra_id}'
            elif extra_name and not extra_name.startswith('No '):
                extra_key = ('name', extra_name)
                extra_label = extra_name
            else:
                extra_key = ('missing',)
                extra_label = f'(No {noun} selected)'
            extra_counts[extra_key] += 1
            extra_labels[extra_key] = extra_label
            extra_members.setdefault(extra_key, []).append(entry)
        _render_review_stacked_count_chart(title, _review_count_chart_rows(extra_counts, extra_labels, total, members=extra_members), total, len(extra_counts))
'''

import argparse
import ast
import re
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

REQUIRED = ("render_review_stacked_count_charts", "_review_count_chart_rows", "_dom_stats")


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
        raise ValueError("Run scripts/add-tooltip-information-for-stacked-bar.py first (missing: " + ", ".join(missing) + ").")
    node = functions["render_review_stacked_count_charts"]
    body = text.segment(node)
    if "Broodmare Sire Count" in body:
        return source_text, False
    last = "    _render_review_stacked_count_chart('Stallion Count', stallion_rows, total, len(stallion_counts))\n"
    for old, new in (
        (last, last + EXTRA),
        ("Show venue, jockey, trainer and stallion count charts", "Show venue, jockey, trainer, stallion, owner, farm, region and broodmare sire count charts"),
        ("'Venue, Jockey, Trainer and Stallion Dominance'", "'Venue, Jockey, Trainer, Stallion, Owner, Farm, Region and Broodmare Sire Dominance'"),
        ("venue, jockey, trainer and stallion. Missing", "venue, jockey, trainer, stallion, horse owner, breeding farm, breeding region and broodmare sire. Missing"),
    ):
        body = replace_once(body, old, new, "render_review_stacked_count_charts")
    start, end = text.span(node)
    updated = source_text[:start] + text.out(body) + source_text[end:]
    parsed = ast.parse(body).body[0]
    tree.body[tree.body.index(node)] = parsed
    compile(updated, "<add-horse-owner-and-more>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the dominance charts.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add owner, farm, region and broodmare sire dominance charts.")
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
        print("The extra dominance charts are already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-more-dominance-charts-{stamp}.bak")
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
