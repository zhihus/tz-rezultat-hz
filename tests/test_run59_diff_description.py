# -*- coding: utf-8 -*-
"""Тест run-59 (Часть E): diff_description.py — новое описание vs старое.

По spec pipeline-scripts: «A new script diff_description.py MUST accept an
old and a new description and print ONLY the changed fragments; it is used
after the first description approval to publish diffs instead of
re-pasting the full document.»

Сценарии:
1) diff-changed-fragments: однострочная правка → печатаются ТОЛЬКО
   изменённые строки (добавленная + удалённая); неизменённые строки в
   выводе НЕ должны присутствовать.
2) diff-no-change: старое == новое → маркер «изменений нет», код 0.
3) diff-new-text: новое описание текстом (--new-text), не файлом.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _run(*args):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "diff_description.py")]
                       + list(args), capture_output=True)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def _write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


# ── 1) только изменённые фрагменты ─────────────────────────────────────
old = ("Строка А — общая.\n"
       "Строка Б — изменена.\n"
       "Строка В — общая.\n")
new = ("Строка А — общая.\n"
       "Строка Б — новая формулировка.\n"
       "Строка В — общая.\n")
d = tempfile.mkdtemp(prefix="run59_diff_")
old_p = os.path.join(d, "old.md")
new_p = os.path.join(d, "new.md")
_write(old_p, old)
_write(new_p, new)

rc, out = _run("--old", old_p, "--new", new_p)
run("diff-rc-0", rc == 0)
run("diff-prints-added", "Строка Б — новая формулировка." in out)
run("diff-prints-removed", "Строка Б — изменена." in out)
run("diff-omits-unchanged", "Строка А — общая." not in out
    and "Строка В — общая." not in out)


# ── 2) без изменений ────────────────────────────────────────────────────
rc, out = _run("--old", old_p, "--new", old_p)
run("diff-no-change-rc", rc == 0)
run("diff-no-change-marker", "изменений нет" in out.lower())


# ── 3) новое описание текстом ───────────────────────────────────────────
rc, out = _run("--old", old_p, "--new-text", new)
run("diff-new-text-rc", rc == 0)
run("diff-new-text-prints-added", "Строка Б — новая формулировка." in out)


fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)