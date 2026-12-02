# -*- coding: utf-8 -*-
"""Тест гигиены .gitignore: исходники презентации не попадают в коммит.

Негатив (до фикса): папка `скриншоты-презентации/` (скриншоты заказчика)
не игнорируется — `git status` показывает её как untracked, любой
`git add -A` утащит данные заказчика в репозиторий.
Позитив: путь игнорируется, шаблон заякорен на корень (одноимённая
папка глубже в дереве НЕ игнорируется), папка не показана как untracked.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FOLDER = "скриншоты-презентации"
PATTERN = f"/{FOLDER}/"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True)


def ignored(rel_path):
    """True — путь покрыт .gitignore (git check-ignore по имени пути)."""
    r = git("check-ignore", "-q", "--", rel_path)
    return r.returncode == 0


# --- 1. .gitignore содержит заякоренный шаблон
gitignore = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
lines = [ln.strip() for ln in gitignore.splitlines()]
run("pattern-present", PATTERN in lines)

# --- 2. скриншот заказчика игнорируется
run("screenshot-ignored", ignored(f"{FOLDER}/Скриншот1.jpg"))

# --- 3. шаблон заякорен: одноимённая папка глубже в дереве НЕ игнорируется
run("nested-same-name-not-ignored",
    not ignored(f".zcode/skills/tz-rezultat-hz/references/{FOLDER}/x.jpg"))

# --- 4. папка не показывается как untracked (в чистом клоне её нет — пропуск)
if os.path.isdir(os.path.join(ROOT, FOLDER)):
    st = git("status", "--porcelain", "--untracked-files=all", "--", FOLDER)
    run("folder-not-untracked", st.stdout.strip() == b"")
else:
    run("folder-not-untracked (папки нет — пропуск)", True)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
