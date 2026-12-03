# -*- coding: utf-8 -*-
"""Тест init_project.py на канонической раскладке образцов.

Дефект 2026-11-20 (живой прогон): init_project сканировал ТОЛЬКО
верхний уровень --samples; образцы в references/business/ +
references/tech/ (эталонная раскладка) не находились вовсе — в проект
переехали только технические (модель вызвала с --samples references/tech),
бизнес остались в исходной папке.

Негатив (до фикса): --samples references/ (образцы в подпапках) →
«перемещено: 0».
Позитив: оба типа переехали по своим подпапкам проекта; исходная
папка не удалена (файлы ПЕРЕМЕЩЕНЫ), повторы — skipped.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IP = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "init_project.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="ip-layout-")
refs = os.path.join(work, "references")
biz = os.path.join(refs, "business")
tech = os.path.join(refs, "tech")
os.makedirs(biz)
os.makedirs(tech)
B = "Ромашка_ТЗ_ФР.X.01_V1.docx"
T = "Приложение к ТЗ ФР.X.01_V1.docx"
open(os.path.join(biz, B), "w").write("b")
open(os.path.join(tech, T), "w").write("t")
open(os.path.join(work, "projects.yaml"), "w", encoding="utf-8").write(
    "projects:\n- name: Демо\n  customer: ''\n  created: ''\n")

r = subprocess.run([PY, "-I", IP, "--work", work, "--name", "Демо",
                    "--samples", refs],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
out = r.stdout or ""
proj = os.path.join(work, "projects", "Демо", "references")
run("business-moved", os.path.isfile(os.path.join(proj, "business", B)))
run("tech-moved", os.path.isfile(os.path.join(proj, "tech", T)))
run("moved-count-2", "2" in out and "уже там: 0" in out)
# исходные файлы перемещены (не скопированы)
run("sources-gone", not os.path.isfile(os.path.join(biz, B))
    and not os.path.isfile(os.path.join(tech, T)))
# повторный прогон — исходники уже перемещены, ничего не находит (идемпотентен)
r2 = subprocess.run([PY, "-I", IP, "--work", work, "--name", "Демо",
                     "--samples", refs],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("re-run-skipped", "перемещены в references/ (business/tech): 0; уже там: 0"
    in (r2.stdout or ""))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
