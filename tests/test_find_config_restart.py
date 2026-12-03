# -*- coding: utf-8 -*-
"""Тест: find_config.py при создании/обновлении v8project.yaml
печатает сообщение «Чтобы продолжить составление ТЗ, перезапустите
{Харнесс}.» и выходит с кодом 42 (решение 2026-11-20: модель НЕ
анализирует «включён ли плагин» — скрипт решил за неё).

Негатив (до фикса): rc 0, сообщения нет — модель остаётся думать сама.
Позитив: первое запуск — rc 42 + сообщение с именем харнесса;
повторный (файл актуален) — rc 0, сообщения нет.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "find_config.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# фикстура: выгрузка Designer (cf/Configuration.xml) в корне рабочей папки
work = tempfile.mkdtemp(prefix="fc-restart-")
cfg = os.path.join(work, "cf")
os.makedirs(cfg)
open(os.path.join(cfg, "Configuration.xml"), "w").write("<x/>")

MSG = "[USER_MESSAGE]"

r1 = subprocess.run([PY, "-I", FC, "--path", work, "--work", work,
                     "--harness", "zcode"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("created-exit-42", r1.returncode == 42)
run("message-printed-once", (r1.stdout or "").count(MSG) == 1
    and "ZCode" in (r1.stdout or "")
    and "Работа остановлена до перезапуска сессии." in (r1.stdout or ""))

r2 = subprocess.run([PY, "-I", FC, "--path", work, "--work", work,
                     "--harness", "claude-code"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("actual-exit-0", r2.returncode == 0)
run("actual-no-message", MSG not in (r2.stdout or ""))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
