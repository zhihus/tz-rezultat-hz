# -*- coding: utf-8 -*-
"""Тест sync_check: дисциплина зеркал (урок 2026-11-19, дефект —
вторая установка ~/.agents отстала на 15 коммитов; конвейер README —
на один).

Негатив (до фикса): рассинхрон никто не ловит — зеркало/установка молча
используют устаревший код.
Позитив: sync_check находит (а) отличающийся файл, (б) отсутствующий
файл, (в) лишний файл в структурном зеркале; чистое зеркало — PASS.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts",
                      "sync_check.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def mk(dirs_files):
    d = tempfile.mkdtemp(prefix="sync-")
    for rel, content in dirs_files.items():
        p = os.path.join(d, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(content)
    return d


def chk(skill, mirror, flat=False):
    return subprocess.run([sys.executable, SCRIPT, "--skill", skill,
                           "--mirror", mirror, "--flat" if flat else "--tree"],
                          capture_output=True)


# --- 1. структурное зеркало (вторая установка): рассинхрон контента
skill = mk({"scripts/a.py": "v2", "references/r.md": "x"})
inst = mk({"scripts/a.py": "v1", "references/r.md": "x"})
r = chk(skill, inst)
run("content-drift-fail", r.returncode != 0 and "a.py" in r.stdout.decode("utf-8", "replace"))

# --- 2. отсутствующий файл в зеркале
inst2 = mk({"scripts/a.py": "v2"})
r = chk(skill, inst2)
out = r.stdout.decode("utf-8", "replace")
run("missing-file-fail", r.returncode != 0 and "r.md" in out)

# --- 3. лишний файл в структурном зеркале (зеркало = точная структура)
inst3 = mk({"scripts/a.py": "v2", "references/r.md": "x", "bundle/old.md": "y"})
r = chk(skill, inst3)
run("extra-file-fail", r.returncode != 0 and "old.md" in r.stdout.decode("utf-8", "replace"))

# --- 4. чистое структурное зеркало
r = chk(skill, inst3)
os.remove(os.path.join(inst3, "bundle", "old.md"))
r = chk(skill, inst3)
run("clean-tree-pass", r.returncode == 0)

# --- 5. плоское зеркало (конвейер): superset разрешён, общие файлы — равны
konv = mk({"a.py": "v2", "tz_tool.py": "only-mirror", "README.md": "konv-readme"})
r = chk(os.path.join(skill, "scripts"), konv, flat=True)
run("flat-superset-pass", r.returncode == 0)

# --- 6. плоское зеркало: общий файл отличается
open(os.path.join(konv, "a.py"), "w", encoding="utf-8").write("v3")
r = chk(skill, konv, flat=True)
run("flat-drift-fail", r.returncode != 0 and "a.py" in r.stdout.decode("utf-8", "replace"))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
