# -*- coding: utf-8 -*-
"""Тест функциональной проверки LibreOffice в preflight.

Негатив (до фикса): check_libreoffice только ищет PATH — нет слова
«конверт» (реальный headless-конверт) в отчёте.
Позитив: найденный soffice реально конвертирует DOCX→PDF (или честный
WARN с ДЕЙСТВИЕМ, если конверт упал).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


out = preflight.check_libreoffice()
joined = " ".join(out or [])
print(joined)
run("functional-verdict", "конверт" in joined.lower())
run("verdict-ok-or-explicit-warn", ("OK" in joined and "конверт" in joined.lower())
    or ("WARN" in joined and "ДЕЙСТВИЕ" in joined))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
