# -*- coding: utf-8 -*-
"""Тест main() preflight: сквозной запуск без NameError.

Дефект 2026-11-20 (живой прогон): в main() строки 721/730 ссылались
на несуществующий OUT (мусор рефакторинга) — префлайт печатал все
проверки, но падал в конце NameError. Негатив: рабочая папка с
projects/ (ветка check_layout) → returncode 0 и без NameError.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PF = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "preflight.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="pf-main-")
os.makedirs(os.path.join(work, "references", "business"))
os.makedirs(os.path.join(work, "projects", "demo", "references"))
open(os.path.join(work, "references", "business",
                  "Ромашка_ТЗ_ФР.X.01_V1.docx"), "w").write("b")
open(os.path.join(work, "projects", "demo", "references",
                  "Ромашка_ТЗ_ФР.X.01_V1.docx"), "w").write("b")

r = subprocess.run([PY, "-I", PF, "--work", work],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
# PF-03: свежая рабочая папка содержит обязательный FAIL (pinned packages) →
# ненулевой код возврата; падения отсутствующего результата НЕТ
run("no-crash", r.returncode == 1 and "NameError" not in (r.stderr or ""))
run("no-nameerror", "NameError" not in (r.stderr or ""))
run("report-printed", "== КОНЕЦ ОТЧЁТА" in (r.stdout or ""))

# R1: рабочая папка недоступна — тяжёлые проверки пропускаются
bad = tempfile.mkdtemp(prefix="pf-main-bad-")
os.rmdir(bad)  # папка отсутствует целиком
r2 = subprocess.run([PY, "-I", PF, "--work", bad],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
out2 = r2.stdout or ""
# PF-07/PF-03: find_config падает (нет рабочей папки) — FAIL фиксируется,
# тяжёлые проверки не запускаются, итог ненулевой
run("early-exit-no-unica", "Unica" not in out2 and ("find_config" in out2 or "папка не существует" in out2))
run("early-exit-exit-code", r2.returncode == 1)
run("early-exit-report", "КОНЕЦ ОТЧЁТА" in out2)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
