# -*- coding: utf-8 -*-
"""Тест _find_skill_dir (verify_template): находит копию префлайта в корне cwd.

Негатив (до фикса): свежая папка, где скилл лежит ТОЛЬКО в корне
(<cwd>/format-agent-skill — как копирует preflight), а .zcode/skills нет
→ «скилл не найден» (fallback на скилловый .zcode, которого нет).
Позитив: корневая копия находится; старые пути (dev, cwd/.zcode) не сломаны.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VT_PATH = os.path.join(HERE, "..", "конвейер", "verify_template.py")
sys.path.insert(0, os.path.dirname(VT_PATH))

import verify_template as vtmod  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")





# --- негатив: только корневая копия (свежий проект); __file__ изолируем,
# чтобы dev-путь головного репо не перехватывал поиск ---
tmp = tempfile.mkdtemp(prefix="find-skill-")
os.makedirs(os.path.join(tmp, "format-agent-skill"))
cwd = os.getcwd()
os.chdir(tmp)
old_file = vtmod.__file__
try:
    vtmod.__file__ = os.path.join(tmp, "verify_template.py")
    found = vtmod._find_skill_dir()
    ok = os.path.basename(os.path.normpath(found)) == "format-agent-skill" and \
        os.path.dirname(os.path.normpath(found)) == os.path.normpath(tmp)
finally:
    vtmod.__file__ = old_file
    os.chdir(cwd)
run("root-copy-found", ok)

# --- позитив: dev-путь не сломан (cwd = головной проект) ---
found = vtmod._find_skill_dir()
run("dev-path-still-found", "format-agent-skill" in found and os.path.isdir(found))

# --- позитив: cwd/.zcode/skills путь не сломан ---
tmp2 = tempfile.mkdtemp(prefix="find-skill2-")
os.makedirs(os.path.join(tmp2, ".zcode", "skills", "format-agent-skill"))
os.chdir(tmp2)
old_file = vtmod.__file__
try:
    vtmod.__file__ = os.path.join(tmp2, "verify_template.py")
    found = vtmod._find_skill_dir()
finally:
    vtmod.__file__ = old_file
    os.chdir(cwd)
run("zcode-skills-path-still-found",
    os.path.realpath(found).startswith(os.path.realpath(tmp2)))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
