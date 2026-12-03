# -*- coding: utf-8 -*-
"""Тест --png-only (verify_template): рендер PNG любого DOCX без гейтов.

Нужен судье гейта 2: пары «страница образца ↔ страница шаблона».
Негатив (до фикса): флага нет → argparse exit 2.
Позитив: PNG-файлы page_N.png появились в out_dir, отчёт «Рендер PNG».
"""
import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import run_tests as RT  # noqa: E402

VERIFY = os.path.join(ROOT, "конвейер", "verify_template.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


spec, doc, template = RT.spec_and_doc()

# негатив/позитив одним флагом: до фикса exit=2, после — 0
out = tempfile.mkdtemp(prefix="png-only-")
r = subprocess.run([sys.executable, VERIFY, template, "--out", out, "--png-only"],
                   capture_output=True, cwd=ROOT)
pngs = sorted(glob.glob(os.path.join(out, "page_*.png")))
text = (r.stdout + r.stderr).decode("utf-8", "replace")
if "--png-only" not in text and r.returncode == 2:
    run("png-only-arg-accepted", False)  # флага ещё нет — негатив
else:
    run("png-only-arg-accepted", True)
    run("png-only-renders", r.returncode == 0 and len(pngs) >= 1)
    run("png-only-no-gate-verbs", "Плотность" not in text and "Скелет" not in text)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
