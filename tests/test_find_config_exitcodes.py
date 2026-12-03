# -*- coding: utf-8 -*-
"""PF-07: контракт кодов возврата find_config.py.

0 — путь валиден (связка найдена или нет);
2 — путь не существует / не является каталогом;
1 — PyYAML отсутствует (не тестируется: требуется рантайм без yaml,
    окружение portable всегда его имеет);
42 — v8project.yaml создан/обновлён (покрыто test_find_config_restart.py).
"""
import os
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


missing = os.path.join(tempfile.gettempdir(), "pf-no-such-dir-xyz123")
r = subprocess.run([PY, "-I", FC, "--path", missing],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
run("missing-path-exit-2", r.returncode == 2)
run("missing-path-report", "папка не существует" in (r.stdout or ""))

with tempfile.TemporaryDirectory() as td:
    afile = os.path.join(td, "a-file.txt")
    open(afile, "w").write("x")
    r = subprocess.run([PY, "-I", FC, "--path", afile],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    run("file-path-exit-2", r.returncode == 2)

with tempfile.TemporaryDirectory() as td:
    r = subprocess.run([PY, "-I", FC, "--path", td, "--work", td],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    run("valid-empty-path-exit-0", r.returncode == 0)
    run("valid-empty-report", "связки 1С нет" in (r.stdout or ""))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
