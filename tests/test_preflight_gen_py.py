# -*- coding: utf-8 -*-
"""Тест авто-ремонта мёртвого pywin32 gen_py-кэша в preflight.

Preflight не изменяет повреждённый gen_py-кэш; отдельный helper может перенести
папку со .pyc-без-.py в резервную папку по явному вызову,
и Word COM проверка повторяется.
"""
import os
import shutil
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# изолированная gen_py-структура во временной папке
work = tempfile.mkdtemp(prefix="genpy-")
guid = "00020905-0000-0000-C000-000000000046x0x8x7"
corrupt = os.path.join(work, "gen_py", "3.11", guid)
os.makedirs(corrupt)
open(os.path.join(corrupt, "Document.cpython-311.pyc"), "w").write("x")
open(os.path.join(corrupt, "Range.cpython-311.pyc"), "w").write("x")

# здоровая папка с .py — не трогаем
good_guid = "11111111-1111-1111-1111-111111111111"
good = os.path.join(work, "gen_py", "3.11", good_guid)
os.makedirs(good)
open(os.path.join(good, "Good.py"), "w").write("x")
open(os.path.join(good, "Good.cpython-311.pyc"), "w").write("x")

corrupt_dirs = preflight._gen_py_corrupt_dirs(gen_py_root=os.path.join(work, "gen_py"))
run("detect-corrupt", corrupt in corrupt_dirs and good not in corrupt_dirs)

repaired = preflight._repair_gen_py_cache(corrupt_dirs, gen_py_root=os.path.join(work, "gen_py"))
run("repair-moves-to-backup", os.path.isdir(repaired[0]) and "gen_py_backup" in repaired[0])
run("corrupt-gone", not os.path.exists(corrupt))
run("healthy-untouched", os.path.exists(good))

# полный прогон check_word_com с мёртвым кэшем — не должен падать
import io
import contextlib
corrupt2 = os.path.join(work, "gen_py", "3.11", "22222222-2222-2222-2222-222222222222")
os.makedirs(corrupt2)
open(os.path.join(corrupt2, "Stale.cpython-311.pyc"), "w").write("x")
buf = io.StringIO()
with mock.patch.object(preflight, "_target", return_value="win-x64"):
    with contextlib.redirect_stdout(buf):
        preflight.check_word_com(gen_py_root=os.path.join(work, "gen_py"))
joined = buf.getvalue()
run("word-probe-reports", "Word COM" in joined)
run("corrupt-cache-warns", "[WARN]" in joined and "gen_py" in joined)
run("phase-a-does-not-move-corrupt-cache", os.path.isdir(corrupt2))

shutil.rmtree(work, ignore_errors=True)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
