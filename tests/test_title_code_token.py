# -*- coding: utf-8 -*-
"""Тест Б5: код референса в титульном блоке токенизируется в [КОД].

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): титул шаблона содержал
литеральный код референса («…1-10»); render_md --set подставляет только
токены → финал получил бы чужой код (обход: ручная замена на [КОД]).

Негатив (до фикса): литеральный код остаётся в title_block.
Позитив: код → [КОД] в абзацах титула и в строках блока подписей;
строки без кода не меняются.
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


tb = [
    {"text": "Приложение к ТЗ ФР.А.01.04.1-10", "placeholder": False,
     "bold": True, "caps": False, "size_pt": 14},
    {"text": "УТВЕРЖДАЮ", "placeholder": False, "bold": True,
     "caps": True, "size_pt": 12},
    {"sig_rows": [["Приложение к ТЗ ФР.А.01.04.1-10", "ООО «Ромашка»"],
                  ["Версия: V1", ""]],
     "sig_bold": [[True, False], [False, False]]},
]

out = extract_spec._tokenize_code_title(tb)
s = str(out)
run("no-literal-code", "ФР.А.01.04.1-10" not in s)
run("token-present", "[КОД]" in s)
run("plain-untouched", "УТВЕРЖДАЮ" in s and "ООО «Ромашка»" in s)
run("input-not-mutated", "ФР.А.01.04.1-10" in str(tb))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
