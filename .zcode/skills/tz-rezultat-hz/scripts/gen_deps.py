#!/usr/bin/env python
"""Generate references/deps.yaml from references/deps.template.ru.yaml.

The ready file ships with the skill and is never hand-edited. The only
meaningful per-user edit — flipping `enabled: false` on a row — happens in
the installed copy (per machine); the published file is always generated.
"""
import argparse
import os
import sys

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_TEMPLATE = os.path.join(_SKILL_DIR, "references", "deps.template.ru.yaml")
_DEFAULT_OUTPUT = os.path.join(_SKILL_DIR, "references", "deps.yaml")

_HEADER = "# Generated from deps.template.ru.yaml by scripts/gen_deps.py -- do not edit by hand\n"


def _norm_item(item):
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        return ": ".join("%s: %s" % (k, v) for k, v in item.items()).strip()
    return str(item).strip()


def load_template(template_path=None):
    """Return ordered list of (section, name). Raises on unreadable file."""
    from yaml import safe_load
    with open(template_path or _DEFAULT_TEMPLATE, encoding="utf-8") as f:
        data = safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("шаблон не является словарём секций")
    entries = []
    for section, items in data.items():
        if not isinstance(items, list):
            continue
        for it in items:
            name = _norm_item(it)
            if name:
                entries.append((section, name))
    return entries


def build_ready(entries):
    """Return the ready-file text (header + yaml)."""
    from yaml import safe_dump
    data = {}
    for section, name in entries:
        data.setdefault(section, []).append({"name": name, "enabled": True})
    return _HEADER + safe_dump(data, allow_unicode=True, sort_keys=False,
                               default_flow_style=False, width=120)


def main():
    ap = argparse.ArgumentParser(description="Generate deps.yaml from the template")
    ap.add_argument("--template", default=_DEFAULT_TEMPLATE)
    ap.add_argument("--output", default=_DEFAULT_OUTPUT)
    args = ap.parse_args()
    try:
        entries = load_template(args.template)
    except Exception as e:
        print("gen_deps: шаблон не читается: %s" % str(e)[:200], file=sys.stderr)
        return 1
    if not entries:
        print("gen_deps: шаблон пуст — записей нет", file=sys.stderr)
        return 1
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(build_ready(entries))
    print("gen_deps: %s записей → %s" % (len(entries), args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
