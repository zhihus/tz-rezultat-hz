# -*- coding: utf-8 -*-
"""Тест init_project: тз/, settings.yaml; D10 (прогон -59): коды из имён
ОБРАЗЦОВ — это существующие ТЗ библиотеки, «НОВОЕ ТЗ» по ним НЕ
печатается (шум вводил в заблуждение). КОД нового ТЗ — вопрос §2 п.4.

Негатив (до фикса): «НОВОЕ ТЗ <код образца>» печаталось 5+ раз.
Позитив: только «есть в тз/» или молчание; папки и settings создаются.
"""
import os
import subprocess
import sys
import tempfile

from docx import Document  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INIT = os.path.join(ROOT, "конвейер", "init_project.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="init-tz-")
samples = os.path.join(work, "samples")
os.makedirs(samples)
# бизнес-образец: Заказчик_ТЗ_ФР.Т.01_V1.docx
Document().save(os.path.join(samples, "Заказчик_ТЗ_ФР.Т.01_V1.docx"))
# тех-образец: Приложение к ТЗ ФР.Т.01_V1.docx
Document().save(os.path.join(samples, "Приложение к ТЗ ФР.Т.01_V1.docx"))

r = subprocess.run([sys.executable, INIT, "--work", work, "--name", "Тест",
                    "--samples", samples], capture_output=True)
out = (r.stdout + r.stderr).decode("utf-8", "replace")
proj = os.path.join(work, "projects", "Тест")
run("dirs-created", os.path.isdir(os.path.join(proj, "версии"))
    and os.path.isdir(os.path.join(proj, "тз"))
    and os.path.isdir(os.path.join(proj, "profiles")))
run("settings-created", os.path.exists(os.path.join(work, "settings.yaml"))
    and "verify_report: off" in open(os.path.join(work, "settings.yaml"), encoding="utf-8").read())
run("no-false-new-tz", "НОВОЕ ТЗ" not in out)

# повторный запуск после создания тз/ФР.Т.01 → уже известное ТЗ
os.makedirs(os.path.join(proj, "тз", "ФР.Т.01"))
r2 = subprocess.run([sys.executable, INIT, "--work", work, "--name", "Тест",
                     "--samples", samples], capture_output=True)
out2 = (r2.stdout + r2.stderr).decode("utf-8", "replace")
run("known-tz-no-question", "НОВОЕ ТЗ" not in out2)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
