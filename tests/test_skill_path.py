# -*- coding: utf-8 -*-
"""8.1: sys.path содержит _SKILL_DIR не более одного раза, многократный
вызов _ensure_skill_path идемпотентен."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


_ensure_skill_path = preflight._ensure_skill_path
for _ in range(5):
    _ensure_skill_path()

count = sys.path.count(preflight._SKILL_DIR)
run("skill-dir-once", count == 1)

count_scripts = sys.path.count(preflight._SCRIPTS_DIR)
run("scripts-dir-once", count_scripts == 1)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
