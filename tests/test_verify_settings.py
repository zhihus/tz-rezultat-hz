# -*- coding: utf-8 -*-
"""Тест settings.yaml (verify_report): отчёт_проверки.md отключаем настройкой.

Негатив (до фикса): файл отчёта пишется ВСЕГДА, настройка не читается.
Позитив: settings.yaml verify_report: off → файла нет, вердикт в stdout;
verify_report: on (или нет файла настроек... нет — по решению владельца
по умолчанию off) → файл есть.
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

# --- негатив/позитив 1: verify_report: off → файла нет, вердикт в stdout ---
work = tempfile.mkdtemp(prefix="settings-off-")
os.makedirs(os.path.join(work, "проекты", "X"))
os.makedirs(os.path.join(work, "тз", "ФР.Т.01"))
import json, shutil  # noqa: E402
tpl = os.path.join(work, "тз", "ФР.Т.01", "шаблон.docx")
shutil.copy(template, tpl)
sp = os.path.join(work, "проекты", "X", "spec.json")
json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
io_open = open(os.path.join(work, "settings.yaml"), "w", encoding="utf-8")
io_open.write("settings:\n  verify_report: off\n")
io_open.close()
r = subprocess.run([sys.executable, VERIFY, sp, tpl, "-o",
                    os.path.join(work, "тз", "ФР.Т.01", "отчёт_проверки.md")],
                   capture_output=True, cwd=work)
out = (r.stdout + r.stderr).decode("utf-8", "replace")
no_report = not glob.glob(os.path.join(work, "тз", "**", "отчёт_проверки.md"), recursive=True)
run("off-no-file", no_report and "verify_report" in out)

# --- позитив 2: verify_report: on → файл есть ---
io_open = open(os.path.join(work, "settings.yaml"), "w", encoding="utf-8")
io_open.write("settings:\n  verify_report: on\n")
io_open.close()
r = subprocess.run([sys.executable, VERIFY, sp, tpl, "-o",
                    os.path.join(work, "тз", "ФР.Т.01", "отчёт_проверки.md")],
                   capture_output=True, cwd=work)
has_report = os.path.exists(os.path.join(work, "тз", "ФР.Т.01", "отчёт_проверки.md"))
run("on-file-written", has_report)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
