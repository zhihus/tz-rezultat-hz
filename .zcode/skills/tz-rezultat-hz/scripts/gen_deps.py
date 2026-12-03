#!/usr/bin/env python
"""Generate references/deps.yaml from references/deps.template.ru.yaml.

The ready file ships with the skill and is never hand-edited. The only
meaningful per-user edit — flipping `enabled: false` on a row (and only on
an optional row) — happens in the installed copy (per machine); the
published file is always generated.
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
        if "name" in item:
            return str(item.get("name") or "").strip()
        return ": ".join("%s: %s" % (k, v) for k, v in item.items()).strip()
    return str(item).strip()


def load_template(template_path=None):
    """Return ordered list of (section, name). Raises on unreadable file."""
    return [(section, meta["name"]) for section, meta in load_template_full(template_path)]


def load_template_full(template_path=None):
    """Return ordered list of (section, {"name", "required", "platforms"})."""
    from yaml import safe_load
    with open(template_path or _DEFAULT_TEMPLATE, encoding="utf-8") as f:
        data = safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("шаблон не является словарём секций")
    entries = []
    for section, items in data.items():
        if not isinstance(items, list):
            raise ValueError("секция %r не является списком записей" % section)
        for it in items:
            if isinstance(it, str):
                name = it.strip()
                meta = {"name": name, "required": True, "platforms": None}
            elif isinstance(it, dict):
                name = str(it.get("name") or "").strip()
                if not name:
                    raise ValueError("запись секции %r без имени" % section)
                req = it.get("required", True)
                if not isinstance(req, bool):
                    raise ValueError("запись %r: required должен быть boolean" % name)
                plat = it.get("platforms")
                if plat is not None and not (isinstance(plat, list) and all(isinstance(p, str) for p in plat)):
                    raise ValueError("запись %r: platforms должен быть списком строк" % name)
                meta = {"name": name, "required": req, "platforms": plat}
            else:
                raise ValueError("запись секции %r имеет неподдерживаемый тип" % section)
            entries.append((section, meta))
    if not entries:
        raise ValueError("шаблон пуст — записей нет")
    return entries


def build_ready(entries):
    """Return the ready-file text (header + yaml)."""
    from yaml import safe_dump
    data = {}
    for section, meta in entries:
        entry = {"name": meta["name"], "enabled": True}
        if not meta.get("required", True):
            entry["required"] = False
        if meta.get("platforms"):
            entry["platforms"] = list(meta["platforms"])
        data.setdefault(section, []).append(entry)
    return _HEADER + safe_dump(data, allow_unicode=True, sort_keys=False,
                               default_flow_style=False, width=120)


def main():
    ap = argparse.ArgumentParser(description="Generate deps.yaml from the template")
    ap.add_argument("--template", default=_DEFAULT_TEMPLATE)
    ap.add_argument("--output", default=_DEFAULT_OUTPUT)
    args = ap.parse_args()
    try:
        entries = load_template_full(args.template)
    except Exception as e:
        print("gen_deps: шаблон не читается: %s" % str(e)[:200], file=sys.stderr)
        return 1
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(build_ready(entries))
    print("gen_deps: %s записей → %s" % (len(entries), args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
