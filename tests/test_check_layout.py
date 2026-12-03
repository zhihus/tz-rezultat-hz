# -*- coding: utf-8 -*-
"""Тест check_layout: дисциплина файлов (урок 2026-11-19).

Негатив (до фикса): скрипта нет → старые версии итога копятся в тз/,
чужие папки в корне проекта никто не ловит.
Позитив: скрипт переносит старые версии в версии/<КОД>/версия-V/,
итог из версия-N → тз/, чужое из корня → temp/; не-итог в тз → FAIL.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts",
                      "check_layout.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="layout-")
proj = os.path.join(work, "projects", "Тест")
os.makedirs(proj)
code = os.path.join(proj, "тз", "ФР.Т.01")
os.makedirs(code)
for v in (1, 2, 3):
    open(os.path.join(code, f"Приложение к ТЗ ФР.Т.01_V{v}.docx"), "w").write("x")
open(os.path.join(code, "чужой.txt"), "w").write("x")
open(os.path.join(proj, "шаблон_ТЗ_1С.docx"), "w").write("t")
os.makedirs(os.path.join(proj, "format-agent-skill"))
v8 = os.path.join(proj, "версии", "ФР.Т.01", "версия-8")
os.makedirs(v8)
open(os.path.join(v8, "Приложение к ТЗ ФР.Т.01_V8.docx"), "w").write("i")

r = subprocess.run([sys.executable, SCRIPT, "--work", work], capture_output=True)
out = (r.stdout + r.stderr).decode("utf-8", "replace")

run("old-versions-moved", os.path.exists(os.path.join(proj, "версии", "ФР.Т.01",
    "версия-1", "Приложение к ТЗ ФР.Т.01_V1.docx"))
    and not os.path.exists(os.path.join(code, "Приложение к ТЗ ФР.Т.01_V1.docx")))
run("current-stays", os.path.exists(os.path.join(code, "Приложение к ТЗ ФР.Т.01_V3.docx")))
run("alien-in-tz-fail", "FAIL" in out and "чужой.txt" in out)
run("itog-from-kitchen-moved", os.path.exists(os.path.join(code,
    "Приложение к ТЗ ФР.Т.01_V8.docx"))
    and not os.path.exists(os.path.join(v8, "Приложение к ТЗ ФР.Т.01_V8.docx")))
run("alien-root-moved", not os.path.exists(os.path.join(proj, "format-agent-skill"))
    and os.path.exists(os.path.join(work, "temp", "Тест", "format-agent-skill")))
run("root-docx-moved-to-tz", not os.path.exists(os.path.join(proj, "шаблон_ТЗ_1С.docx"))
    and os.path.exists(os.path.join(work, "temp", "Тест", "шаблон_ТЗ_1С.docx")))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
