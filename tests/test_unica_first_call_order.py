# -*- coding: utf-8 -*-
"""Регрессия порядка: первый живой вызов Unica — ДО аналитических действий.

Закрепляет (unica-first-call-order):
- в SKILL.md и step-protocol.ru.md маркер «FIRST LIVE CALL (warm-up)»
  присутствует и стоит ПЕРЕД «DESCRIPTION GATE» (check_description.py);
- список запрещённых действий до первого живого вызова закреплён
  (check_description.py, вопросы пользователю, анализ предметной области,
  поиск образцов);
- исключение для перезапуска после find_config (exit 42) закреплено.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


MARK = "FIRST LIVE CALL (warm-up)"
GATE = "DESCRIPTION GATE"

# Запрещённые до первого живого вызова (формулировка на английском —
# наррация скилла; русские реплики сохраняются в question-packs).
FORBIDDEN = [
    "check_description.py",
    "questions to the user",
    "domain analysis",
    "sample search",
]


def check_doc(label, path):
    txt = open(path, encoding="utf-8").read()
    flat = " ".join(txt.split())
    m = flat.find(MARK)
    g = flat.find(GATE)
    run(f"{label}: marker present", m >= 0)
    run(f"{label}: gate present", g >= 0)
    run(f"{label}: marker BEFORE gate", 0 <= m < g)
    for f in FORBIDDEN:
        run(f"{label}: forbidden-list has {f!r}", f in flat)
    run(f"{label}: find_config restart exception",
        "exit 42" in flat and "restart" in flat.lower())


check_doc("SKILL.md", os.path.join(S, "SKILL.md"))
check_doc("step-protocol", os.path.join(S, "references", "step-protocol.ru.md"))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)