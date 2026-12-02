# -*- coding: utf-8 -*-
"""Тест find_samples.py --type: при известном типе документа скрипт
считает и перечисляет ТОЛЬКО образцы этого типа (решение 2026-11-20 —
вопрос «Это образцы?» по своей подпапке, не по всем 8 файлам).

Негатив (до фикса): --type игнорируется — «кандидатов: 8».
Позитив: --type business → 2 бизнес-ТЗ, тех в итог не попадают;
--type tech → 2 приложения; --type business в references/ бизнес-типа
не упоминает; без --type — все кандидаты (старое поведение).
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "find_samples.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="fs-type-")
refs = os.path.join(work, "references")
biz = os.path.join(refs, "business")
tech = os.path.join(refs, "tech")
os.makedirs(biz)
os.makedirs(tech)
open(os.path.join(biz, "Ромашка_ТЗ_ФР.X.01_V1.docx"), "w").write("b")
open(os.path.join(biz, "Ромашка_ТЗ_ФР.Y.02_V3.docx"), "w").write("b")
open(os.path.join(tech, "Приложение к ТЗ ФР.X.01_V1.docx"), "w").write("t")
open(os.path.join(tech, "Приложение к ТЗ ФР.Y.02_V3.docx"), "w").write("t")


def run_fs(extra):
    return subprocess.run([PY, "-I", FS, "--folder", work] + extra,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


r_biz = run_fs(["--type", "business"])
out_biz = r_biz.stdout or ""
run("business-count-only-biz", "кандидатов: 2" in out_biz)
run("business-lists-biz-only",
    "ФР.X.01_V1.docx" in out_biz and "Приложение к ТЗ ФР.X.01" not in out_biz)

r_tech = run_fs(["--type", "tech"])
out_tech = r_tech.stdout or ""
run("tech-count-only-tech", "кандидатов: 2" in out_tech)
run("tech-lists-tech-only",
    "Приложение к ТЗ ФР.X.01_V1.docx" in out_tech
    and "_ТЗ_ФР.X.01" not in out_tech)

r_all = run_fs([])
run("no-type-all-candidates", "кандидатов: 4" in (r_all.stdout or ""))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
