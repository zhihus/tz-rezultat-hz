# -*- coding: utf-8 -*-
"""Полный раннер: элементные тесты (run_tests.py) + все standalone
тесты tests/test_*.py (T1–T6 и др.). Итог — единый вердикт.

Запуск: portable/python/python.exe tests/run_all.py
"""
import glob
import io
import os
import subprocess
import sys
import contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = os.path.join(ROOT, "portable", "python", "python.exe")
if not os.path.exists(PY):
    PY = sys.executable

sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

failed = []

# 1) standalone тесты
standalone = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
for t in standalone:
    r = subprocess.run([PY, "-I", t], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    verdict = ""
    for line in (r.stdout or "").splitlines():
        if "PASS (" in line or "FAIL (" in line:
            verdict = line.strip()
    # код возврата — единственный надёжный признак (консоль может
    # отдать «ИТОГ:» в cp1251-моджибейке)
    ok = r.returncode == 0
    print(f"[{'PASS' if ok else 'FAIL'}] {os.path.basename(t)} — {verdict or 'нет вердикта'}")
    if not ok:
        failed.append(os.path.basename(t))
        print((r.stdout or "")[-500:])

# 2) элементные тесты (золотой эталон)
r = subprocess.run([PY, os.path.join(HERE, "run_tests.py"), "--all"],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
tail = (r.stdout or "").splitlines()[-3:]
print("\n".join(tail))
elem_ok = r.returncode == 0
if not elem_ok:
    failed.append("run_tests.py --all")

print()
print(f"[ИТОГ run_all] {'PASS' if not failed else 'FAIL'} "
      f"(standalone: {len(standalone) - len([f for f in failed if f != 'run_tests.py --all'])}/{len(standalone)}, "
      f"element: {'PASS' if elem_ok else 'FAIL'})")
sys.exit(1 if failed else 0)
