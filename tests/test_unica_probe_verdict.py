# -*- coding: utf-8 -*-
"""Тест дефекта пробы В1 (2026-11-22): preflight считает «индекс готов»
по факту ЛЮБОГО ответа на unica_search — в том числе ошибочного
(error/invalid_state в содержимом). Дефект найден живой пробой:
bootstrap ответил ошибкой «tool is not in the canonical v0.13 profile»
(имя unica_search вместо канонического unica.search), а preflight
напечатал [OK] «индекс готов».

Негатив (до фикса): error-ответ → «индекс готов».
Позитив: error-ответ → FAIL; нормальный ответ → OK.
"""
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


err_resp = {"jsonrpc": "2.0", "id": 2,
            "error": {"code": -32602,
                      "message": "tool is not in the canonical v0.13 profile"}}
ok_resp = {"jsonrpc": "2.0", "id": 2,
           "result": {"content": [{"type": "text", "text": "hits"}]}}
invalid_state = {"jsonrpc": "2.0", "id": 2,
                 "result": {"content": [{"type": "text", "text":
                             '{"summary":"v8project.yaml is present but invalid:'
                             ' ...","diagnostics":[{"code":"invalid_state",'
                             '"outcome":"needsHuman"}]}'}]}}

verdict = preflight._unica_index_verdict
run("error-is-not-ready", verdict(err_resp)[0] == "FAIL")
run("ok-is-ready", verdict(ok_resp)[0] == "OK")
run("invalid-state-is-not-ready", verdict(invalid_state)[0] == "FAIL")
run("probe-uses-dotted-name",
    '"unica.search"' in open(os.path.join(ROOT, ".zcode", "skills",
    "tz-rezultat-hz", "scripts", "preflight.py"), encoding="utf-8").read())

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
