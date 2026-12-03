# -*- coding: utf-8 -*-
"""Регрессия: golden-прогон читает образцы из references/business/
(канонический слот бизнес-ТЗ), а не из удаленного references/business-tz/.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import run_tests as RT  # noqa: E402

failures = []

# 1) run_tests.py: SAMPLES указывает на references/business (рекордный путь)
expected = os.path.join(ROOT, "references", "business")
if os.path.normpath(RT.SAMPLES) != os.path.normpath(expected):
    failures.append(f"run_tests.SAMPLES = {RT.SAMPLES}")

# 2) тест-двойной прогон читает тот же путь
dbl_path = os.path.join(HERE, "test_double_run.py")
src = open(dbl_path, encoding="utf-8", errors="replace").read()
if '"business-tz"' in src or "'business-tz'" in src:
    failures.append("test_double_run.py всё ещё ссылается на business-tz")

# 3) живой код не содержит упоминаний retired-слота (docs/tests/конвейер/.zcode scripts)
live = [os.path.join(ROOT, "tests", f) for f in os.listdir(os.path.join(ROOT, "tests"))]
live += [os.path.join(ROOT, "llms.txt"),
         os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts", "tz_tool.py"),
         os.path.join(ROOT, "конвейер", "tz_tool.py")]
self_path = os.path.abspath(__file__)
for path in live:
    if not os.path.isfile(path):
        continue
    if os.path.abspath(path) == self_path:
        continue
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        continue
    if "business-tz" in text:
        failures.append(f"{os.path.relpath(path, ROOT)} ссылается на business-tz")

actual = os.path.normpath(RT.SAMPLES)
ok = not failures and actual == os.path.normpath(expected)
print(f"ИТОГ: {'FAIL' if failures else 'PASS'} "
      f"({'slot=' + os.path.relpath(actual, ROOT)})")
for f in failures:
    print("  FAIL:", f)
sys.exit(1 if failures else 0)
