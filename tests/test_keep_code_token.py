# -*- coding: utf-8 -*-
"""Тест Б5 (keep): substitute_keep НЕ разворачивает токен [КОД | пример: X]
в литеральный код референса — код всегда остаётся токеном [КОД]
(фактический код подставляет render_md --set КОД=…).

Дефект 2026-11-21: в keep-режиме титул шаблона получил литеральный
«…1-10» референса (обход: ручная замена на [КОД]).

Негатив: substitute_keep на «[КОД | пример: ФР.000.00.00.0-10]» →
литеральный код.
Позитив: остаётся [КОД]; прочие токены разворачиваются как раньше.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import extract_spec

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


obj = {"title_block": [
    {"text": "Приложение к ТЗ [КОД | пример: ФР.000.00.00.0-10]",
     "example_line": "Приложение к ТЗ ФР.000.00.00.0-10"},
    {"text": "Заказчик: [НАИМЕНОВАНИЕ ЗАКАЗЧИКА | пример: ООО «Ромашка»]"},
    {"sig_rows": [["[КОД | пример: ФР.000.00.00.0-15] V1", ""]],
     "sig_bold": [[True, False]]},
]}
out = extract_spec.substitute_keep(obj)
s = str(out)
run("code-still-token", "[КОД" in s and "ФР.000.00.00.0-10" not in s)
run("no-ref-code-anywhere", "1-10" not in s)
run("other-tokens-substituted", "Ромашка" in s)
run("sig-code-token", "[КОД" in str(out["title_block"][2]))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
