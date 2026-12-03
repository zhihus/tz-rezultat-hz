# -*- coding: utf-8 -*-
"""Тест Б10-5.4: шаблон и overrides.json в кухне версии — ЛЕГИТИМНЫЕ
кухонные файлы, не WARN.

Дефект 2026-11-21: check_layout давал спорный WARN «версии/<КОД>/
версия-1/шаблон_ТЗ_1С.docx — не кухонный файл», хотя шаблон по правилам
живёт в кухне версии; overrides.json (Б9) тоже лежит рядом со spec.json.

Негатив (до фикса): WARN на шаблон_ТЗ_1С.docx и overrides.json.
Позитив: чисто; чужой файл (посторонний.docx) по-прежнему WARN.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import check_layout

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="kitchen-")
proj = os.path.join(work, "projects", "Демо")
v1 = os.path.join(proj, "версии", "ФР.Т.00.0-01", "версия-1")
os.makedirs(v1)
for f in ("draft.md", "spec.json", "figs.json", "obj-map.json", "plan.md",
          "шаблон_ТЗ_1С.docx", "overrides.json",
          "исследование.md"):  # Б-методология: артефакт фазы исследования
    open(os.path.join(v1, f), "w", encoding="utf-8").write("x")
os.makedirs(os.path.join(proj, "тз"))
open(os.path.join(work, "projects.yaml"), "w", encoding="utf-8").write(
    "projects:\n- name: Демо\n")

check_layout.OUT.clear()
check_layout.check_project(proj, work)
out = "\n".join(check_layout.OUT)
run("no-warn-template", "шаблон_ТЗ_1С.docx" not in out or "не кухонный" not in out)
run("no-warn-overrides", "overrides.json" not in out or "не кухонный" not in out)
run("no-warn-research", "исследование.md" not in out or "не кухонный" not in out)

for f in ("spec_synonyms.json", "описание_доработки_67.md"):
    open(os.path.join(v1, f), "w", encoding="utf-8").write("x")
check_layout.OUT.clear()
check_layout.check_project(proj, work)
out = "\n".join(check_layout.OUT)
run("no-warn-spec-synonyms", "spec_synonyms.json" not in out or "не кухонный" not in out)
run("no-warn-description", "описание_доработки_67.md" not in out or "не кухонный" not in out)

open(os.path.join(v1, "посторонний.docx"), "w", encoding="utf-8").write("x")
check_layout.OUT.clear()
check_layout.check_project(proj, work)
run("stranger-still-warned", "не кухонный" in "\n".join(check_layout.OUT))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
