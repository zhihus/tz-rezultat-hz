#!/usr/bin/env python
"""Generate references/deps.yaml from references/deps.template.ru.yaml.

The ready file ships with the skill and is never hand-edited. The only
meaningful per-user edit — flipping `enabled: false` on a row (and only on
an optional row) — happens in the installed copy (per machine); the
published file is always generated.

The template is the sole authoring source. Validation: unique ids, name,
phase (A|B), required bool, enabled bool, platforms list of non-empty
strings, no unknown keys, no required+disabled rows, no duplicates.
Generation is deterministic and preserves declaration order.
"""
import argparse
import os
import sys

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_TEMPLATE = os.path.join(_SKILL_DIR, "references", "deps.template.ru.yaml")
_DEFAULT_OUTPUT = os.path.join(_SKILL_DIR, "references", "deps.yaml")

_HEADER = "# Generated from deps.template.ru.yaml by scripts/gen_deps.py -- do not edit by hand\n"
_VALID_PHASES = ("A", "B")
_ALLOWED_KEYS = {"id", "name", "phase", "required", "enabled", "platforms"}


def load_template(template_path=None):
    """Return ordered list of (section, name). Raises on invalid template."""
    return [(section, meta["name"]) for section, meta in load_template_full(template_path)]


def load_template_full(template_path=None):
    """Return ordered list of (section, {"id", "name", "phase", "required",
    "enabled", "platforms"}). Raises ValueError on any invalid declaration."""
    from yaml import safe_load
    with open(template_path or _DEFAULT_TEMPLATE, encoding="utf-8") as f:
        data = safe_load(f)
    if not isinstance(data, dict) or not data:
        raise ValueError("шаблон не является словарём секций")
    entries = []
    seen_ids = set()
    for section, items in data.items():
        if not isinstance(items, list):
            raise ValueError("секция %r не является списком записей" % section)
        if not items:
            raise ValueError("секция %r пуста — нет записей" % section)
        for it in items:
            if not isinstance(it, dict):
                raise ValueError("запись секции %r имеет неподдерживаемый тип: %s"
                                 % (section, type(it).__name__))
            unknown = sorted(set(it) - _ALLOWED_KEYS)
            if unknown:
                raise ValueError("запись секции %r: неизвестные ключи %s"
                                 % (section, ", ".join(unknown)))
            rid = it.get("id")
            if not isinstance(rid, str) or not rid.strip():
                raise ValueError("запись секции %r: id должен быть непустой строкой" % section)
            rid = rid.strip()
            if rid in seen_ids:
                raise ValueError("дублирующийся id: %r" % rid)
            name = it.get("name")
            if not isinstance(name, str) or not name.strip():
                raise ValueError("запись %r: name должен быть непустой строкой" % rid)
            name = name.strip()
            phase = it.get("phase")
            if not isinstance(phase, str) or phase not in _VALID_PHASES:
                raise ValueError("запись %r: phase должен быть точно A или B, получено %r"
                                 % (rid, it.get("phase")))
            if "required" not in it:
                raise ValueError("запись %r: обязательное поле required отсутствует" % rid)
            req = it["required"]
            if not isinstance(req, bool):
                raise ValueError("запись %r: required должен быть boolean" % rid)
            enabled = it.get("enabled", True)
            if not isinstance(enabled, bool):
                raise ValueError("запись %r: enabled должен быть boolean" % rid)
            if req and not enabled:
                raise ValueError("запись %r: обязательная запись не может быть "
                                 "отключена (enabled: false)" % rid)
            plat = it.get("platforms")
            if plat is not None:
                if not (isinstance(plat, list) and plat
                        and all(isinstance(x, str) and x.strip() for x in plat)):
                    raise ValueError("запись %r: platforms должен быть непустым "
                                     "списком строк" % rid)
                plat = [x.strip() for x in plat]
                if len(set(plat)) != len(plat):
                    raise ValueError("запись %r: дублирующиеся платформы" % rid)
            seen_ids.add(rid)
            entries.append((section, {"id": rid, "name": name, "phase": phase,
                                      "required": req, "enabled": enabled,
                                      "platforms": plat}))
    if not entries:
        raise ValueError("шаблон пуст — записей нет")
    return entries


def build_ready(entries):
    """Return the ready-file text (header + yaml). Declaration order preserved."""
    from yaml import safe_dump
    data = {}
    for section, meta in entries:
        entry = {"id": meta["id"], "name": meta["name"], "phase": meta["phase"],
                 "required": meta["required"], "enabled": meta["enabled"]}
        if meta.get("platforms"):
            entry["platforms"] = list(meta["platforms"])
        data.setdefault(section, []).append(entry)
    return _HEADER + safe_dump(data, allow_unicode=True, sort_keys=False,
                               default_flow_style=False, width=120)


def load_generated(path):
    """Load the generated file — ordered list of (section, {"id","name","phase",
    "required","enabled","platforms"}). Raises ValueError on any invalid row."""
    from yaml import safe_load
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.startswith(_HEADER):
        raise ValueError("нет служебной шапки-генератора")
    data = safe_load(text[len(_HEADER):])
    if not isinstance(data, dict) or not data:
        raise ValueError("файл не является словарём секций")
    entries = []
    seen_ids = set()
    for section, items in data.items():
        if not isinstance(items, list):
            raise ValueError("секция %r не является списком записей" % section)
        if not items:
            raise ValueError("секция %r пуста — нет записей" % section)
        for it in items:
            if not isinstance(it, dict):
                raise ValueError("запись секции %r имеет неподдерживаемый тип"
                                 % section)
            unknown = sorted(set(it) - _ALLOWED_KEYS)
            if unknown:
                raise ValueError("запись секции %r: неизвестные ключи %s"
                                 % (section, ", ".join(unknown)))
            rid = it.get("id")
            if not isinstance(rid, str) or not rid.strip():
                raise ValueError("запись секции %r: id должен быть непустой строкой" % section)
            rid = rid.strip()
            if rid in seen_ids:
                raise ValueError("дублирующийся id: %r" % rid)
            name = it.get("name")
            if not isinstance(name, str) or not name.strip():
                raise ValueError("запись %r: name должен быть непустой строкой" % rid)
            name = name.strip()
            phase = it.get("phase")
            if not isinstance(phase, str) or phase not in _VALID_PHASES:
                raise ValueError("запись %r: phase должен быть точно A или B" % rid)
            if "required" not in it:
                raise ValueError("запись %r: обязательное поле required отсутствует" % rid)
            req = it["required"]
            if not isinstance(req, bool):
                raise ValueError("запись %r: required должен быть boolean" % rid)
            enabled = it.get("enabled")
            if not isinstance(enabled, bool):
                raise ValueError("запись %r: enabled должен быть boolean" % rid)
            if req and not enabled:
                raise ValueError("запись %r: обязательная запись отключена" % rid)
            plat = it.get("platforms")
            if plat is not None:
                if not (isinstance(plat, list) and plat
                        and all(isinstance(x, str) and x.strip() for x in plat)):
                    raise ValueError("запись %r: platforms должен быть непустым "
                                     "списком строк" % rid)
                plat = [x.strip() for x in plat]
            seen_ids.add(rid)
            entries.append((section, {"id": rid, "name": name, "phase": phase,
                                      "required": req, "enabled": enabled,
                                      "platforms": plat}))
    if not entries:
        raise ValueError("файл пуст — записей нет")
    return entries


def verify_generated(template_path=None, generated_path=None):
    """Structural equality between template and generated file.

    Returns a list of mismatch descriptions (empty = OK). Raises nothing
    unless the template itself is unreadable/invalid.
    """
    template = load_template_full(template_path)
    try:
        generated = load_generated(generated_path or _DEFAULT_OUTPUT)
    except Exception as e:
        return [" generated file: %s" % str(e)[:200]]
    problems = []
    if len(template) != len(generated):
        problems.append("число записей: шаблон %d, файл %d"
                        % (len(template), len(generated)))
        return problems
    for (t_section, t_meta), (g_section, g_meta) in zip(template, generated):
        if t_section != g_section:
            problems.append("запись %r: сечение %r → %r (порядок/сечения)"
                            % (t_meta["id"], t_section, g_section))
        for key in ("id", "name", "phase", "required", "enabled"):
            if t_meta[key] != g_meta[key]:
                problems.append("запись %r: %s %r → %r (шаблон → файл)"
                                % (t_meta["id"], key, t_meta[key], g_meta[key]))
        if (t_meta["platforms"] or None) != (g_meta["platforms"] or None):
            problems.append("запись %r: platforms %r → %r"
                            % (t_meta["id"], t_meta["platforms"],
                               g_meta["platforms"]))
    return problems


def main():
    ap = argparse.ArgumentParser(description="Generate deps.yaml from the template")
    ap.add_argument("--template", default=_DEFAULT_TEMPLATE)
    ap.add_argument("--output", default=_DEFAULT_OUTPUT)
    ap.add_argument("--check", action="store_true",
                    help="validate the generated file against the template "
                         "without writing")
    args = ap.parse_args()
    try:
        entries = load_template_full(args.template)
    except Exception as e:
        print("gen_deps: шаблон не читается: %s" % str(e)[:200], file=sys.stderr)
        return 1
    if args.check:
        problems = verify_generated(args.template, args.output)
        if problems:
            for p in problems:
                print("gen_deps: DRIFT:%s" % p, file=sys.stderr)
            return 1
        print("gen_deps: generated file matches template (%d записей)" % len(entries))
        return 0
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(build_ready(entries))
    print("gen_deps: %s записей → %s" % (len(entries), args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
