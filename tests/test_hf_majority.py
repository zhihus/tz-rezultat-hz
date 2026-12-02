# -*- coding: utf-8 -*-
"""Тест Б2: колонтитулы мерджатся по БОЛЬШИНСТВУ образцов, а не берутся
только из образца с блоком подписей.

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): для тех-ТЗ подписей нет →
титульный источник (tb_src) — референс; референс (-10) оказался
единственным образцом БЕЗ колонтитулов → spec.header_footer = None при
колонтитулах в 3 из 4 образцов; гейт «Колонтитулы воспроизведены»
проходил впустую (обход: ручная инъекция).

Структура header_footer реалистичная: {'header': {...}, 'footer': {...}};
образец без колонтитулов даёт {'header': None, 'footer': None} (непустой
dict — проверка на «есть контент» обязательна).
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


def _hf(tag):
    return {"header": {"cells": [["р1", "р2"]], "paras": ["шапка " + tag],
                       "grids": [[100, 200]]},
            "footer": {"paras": ["стр-ца из sdt"], "grids": []}}


EMPTY = {"header": None, "footer": None}

specs = [
    {"header_footer": dict(EMPTY)},        # референс без колонтитулов
    {"header_footer": _hf("A")},
    {"header_footer": _hf("B")},
    {"header_footer": _hf("C")},
]

hf = extract_spec._hf_majority(specs)
run("majority-non-none", hf is not None)
run("majority-header", bool((hf or {}).get("header")))
run("majority-footer", bool((hf or {}).get("footer")))

# большинство БЕЗ колонтитулов (в т.ч. «пустые» обёртки) → None
specs2 = [{"header_footer": dict(EMPTY)}, {"header_footer": dict(EMPTY)},
          {"header_footer": _hf("A")}]
run("minority-none", extract_spec._hf_majority(specs2) is None)

# все с колонтитулами → не-None
specs3 = [{"header_footer": _hf("A")}, {"header_footer": _hf("B")}]
run("all-present", extract_spec._hf_majority(specs3) is not None)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
