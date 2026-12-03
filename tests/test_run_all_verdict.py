# -*- coding: utf-8 -*-
"""Регрессионные тесты детектора статусов в tests/run_all.py::verdict.

Подстрока «skip=0» внутри строки «ИТОГ: PASS (4/4, skip=0)» не должна
маскировать PASS под INCOMPLETE. И наоборот: PASS с skip>0 — INCOMPLETE.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from run_all import verdict  # noqa: E402

CASES = [
    ("ИТОГ: PASS (4/4, skip=0)", "PASS"),
    ("ИТОГ: PASS (17/17)", "PASS"),
    ("ИТОГ: PASS (3/4, skip=1)", "INCOMPLETE"),
    ("ИТОГ: SKIP (0/0)", "INCOMPLETE"),
    ("ИТОГ: INCOMPLETE (15/22; пропущено: 7)", "INCOMPLETE"),
    ("ИТОГ: FAIL (2/3)", "FAIL"),
    ("", None),
]

failures = []
for output, expected in CASES:
    status, _ = verdict(output)
    if status != expected:
        failures.append((output, expected, status))

print(f"ИТОГ: {'FAIL' if failures else 'PASS'} "
      f"({len(CASES) - len(failures)}/{len(CASES)})")
for output, expected, status in failures:
    print(f"  FAIL: {output!r}: ожидался {expected}, получен {status}")
sys.exit(1 if failures else 0)
