# -*- coding: utf-8 -*-
"""Тесты check_write (P3, 10.3): контракт True/False.

Не существующая рабочая папка → False (не None). Записываемая → True.
Ошибка записи (OSError) → False.
"""
import os
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# --- нет папки → False (не None, не True) ──────────────────────────────────
nonexistent = os.path.join(tempfile.mkdtemp(prefix="pf-cw-"), "does-not-exist")
ret = preflight.check_write(nonexistent)
run("nonexistent-returns-False", ret is False)

# --- папка существует и доступна → True ─────────────────────────────────────
work = tempfile.mkdtemp(prefix="pf-cw-ok-")
run("writable-returns-True", preflight.check_write(work) is True)

# --- OSError при записи → False ──────────────────────────────────────────────
with mock.patch.object(preflight.tempfile, "NamedTemporaryFile",
                       side_effect=OSError("denied")):
    ret = preflight.check_write(work)
run("oserror-returns-False", ret is False)

# --- main: при недоступной папке полный ранний выход всё ещё работает ───────
import subprocess
PF = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts", "preflight.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
bad = tempfile.mkdtemp(prefix="pf-cw-bad-")
os.rmdir(bad)
r = subprocess.run([PY, "-I", PF, "--work", bad],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
out = r.stdout or ""
run("main-early-exit-report", "КОНЕЦ ОТЧЁТА" in out and "Unica" not in out)
# W02: check_write предшествует внешним/процессам — find_config не должен
# запускаться до guardia записи (ранний выход при недоступной папке)
run("main-early-exit-no-findconfig", "find_config" not in out)
run("main-early-exit-no-harness-check", "[WARN] харнесс" not in out)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
