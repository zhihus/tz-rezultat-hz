# -*- coding: utf-8 -*-
"""Тест: find_config.py — регистрация ассоциации без побочных эффектов (W07).

Скрипт:
- НЕ создаёт и НЕ модифицирует v8project.yaml;
- НЕ управляет рестартом сессии и НЕ печатает сообщений о перезапуске;
- НЕ имеет кода выхода 42 (и не использует --harness);
- регистрирует связку в projects.yaml (только он может писать);
- идемпотентен: повторный запуск не переписывает манифест;
- работает без явного выбора единственного проекта.

Состояние файловой системы до/после сравнивается целиком.
"""
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "find_config.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
MSG = "[USER_MESSAGE]"

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def norm(p):
    return p.replace(os.sep, "/")


def snapshot(root):
    """relpath (с /) -> (kind, sha256) для всех файлов+каталогов."""
    snap = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            with open(full, "rb") as f:
                snap[norm(os.path.relpath(full, root))] = ("f", hashlib.sha256(f.read()).hexdigest())
        for d in dirnames:
            snap[norm(os.path.relpath(os.path.join(dirpath, d), root))] = ("d", "")
    return snap


# фикстура: выгрузка Designer (cf/Configuration.xml) + манифест с одним проектом
work = tempfile.mkdtemp(prefix="fc-restart-")
cfg = os.path.join(work, "cf")
os.makedirs(cfg)
open(os.path.join(cfg, "Configuration.xml"), "w").write("<x/>")
with open(os.path.join(work, "projects.yaml"), "w", encoding="utf-8") as f:
    f.write("projects:\n- name: Тест\n  customer: Заказчик\n")

before = snapshot(work)

r1 = subprocess.run([PY, "-I", FC, "--path", work, "--work", work],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("association-exit-0", r1.returncode == 0)
run("no-restart-message", "перезапуск" not in (r1.stdout or "").lower()
    and "перезапустите сессию" not in (r1.stdout or "").lower())
run("no-user-message", MSG not in (r1.stdout or ""))
run("no-harness-flag-ok", r1.returncode != 2)  # нет --harness → не арг-ошибка
run("no-exit-42", r1.returncode != 42)
run("v8project-not-created",
    not os.path.exists(os.path.join(work, "v8project.yaml")))

# регистрация зафиксировала связку
after_first = snapshot(work)
changed = {rel for rel in after_first
           if rel not in before or after_first[rel] != before[rel]}
added = {rel for rel in after_first if rel not in before}
removed = {rel for rel in before if rel not in after_first}
run("only-projects-yaml-changed",
    (changed | added | removed) <= {"projects.yaml"})
run("no-other-file-changed",
    not (changed - {"projects.yaml"}) and not (added - {"projects.yaml"})
    and not (removed - {"projects.yaml"}))

# идемпотентность: повторный запуск не меняет манифест
snap2 = after_first
r2 = subprocess.run([PY, "-I", FC, "--path", work, "--work", work],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("second-run-exit-0", r2.returncode == 0)
run("second-run-no-user-message", MSG not in (r2.stdout or ""))
run("second-run-no-restart-message", "перезапуск" not in (r2.stdout or "").lower())
after_second = snapshot(work)
run("second-run-no-write", after_second == snap2)

# ни один вызов find_config не удалил/не переписал существующие файлы
run("no-existing-file-touched",
    before.get("cf/Configuration.xml") == after_second.get("cf/Configuration.xml"))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
