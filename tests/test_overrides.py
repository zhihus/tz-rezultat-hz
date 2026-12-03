# -*- coding: utf-8 -*-
"""Тест Б9: overrides-файл решений переживает полный перегон.

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): роль добавлялась в
spec.roles вручную; полный tz_tool run перезаписывал spec (роль
добавлялась дважды / терялась), инъекции колонтитулов обнулялись
(обход: повторные ручные правки, Г5).

Формат overrides.json (рядом со spec.json, в рабочей версии):
  {"roles_add": ["рррРоль"],            — union в spec.roles (без дублей)
   "set": {"header_footer": {...}}}     — перезапись ключей верхнего уровня
                                           (колонтитулы, титул, …)

Негатив (до фикса): apply_overrides отсутствует / роль дублируется /
set не применяется.
Позитив: union без дублей (идемпотентно), set перезаписывает,
перегон (extract) поверх overrides не стирает их.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import tz_tool

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="b9-overrides-")
spec_path = os.path.join(work, "spec.json")
ov_path = os.path.join(work, "overrides.json")
spec = {"roles": ["рррЧтение"], "header_footer": {"header": None},
        "title_block": [{"text": "Приложение к ТЗ"}]}
json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"roles_add": ["рррЧтениеНовое", "рррЧтение"],
           "set": {"header_footer": {"header": {"cells": [["a"]]}}}},
          open(ov_path, "w", encoding="utf-8"), ensure_ascii=False)

tz_tool.apply_overrides(spec_path)
s1 = json.load(open(spec_path, encoding="utf-8"))
run("role-added", "рррЧтениеНовое" in s1["roles"])
run("no-dup", s1["roles"].count("рррЧтение") == 1)
run("set-applied", s1["header_footer"] == {"header": {"cells": [["a"]]}})
run("rest-untouched", s1["title_block"][0]["text"] == "Приложение к ТЗ")

# идемпотентность (повторный перегон)
tz_tool.apply_overrides(spec_path)
s2 = json.load(open(spec_path, encoding="utf-8"))
run("idempotent", s2["roles"] == s1["roles"]
    and s2["header_footer"] == s1["header_footer"])

# нет overrides.json — no-op, spec не ломается
work2 = tempfile.mkdtemp(prefix="b9-none-")
sp2 = os.path.join(work2, "spec.json")
json.dump({"roles": ["x"]}, open(sp2, "w", encoding="utf-8"))
tz_tool.apply_overrides(sp2)
run("no-file-noop", json.load(open(sp2, encoding="utf-8")) == {"roles": ["x"]})

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
