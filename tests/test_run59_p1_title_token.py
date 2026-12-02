# -*- coding: utf-8 -*-
"""Тест P1 (D1, прогон ФР.000.00.00.0-59): токен [КОД] в титуле должен
ставиться на ОБОИХ путях extract — и в одиночном extract_one, и в
intersect_specs — в том числе в pii-режиме keep.

Воспроизведено на каноне 2026-11-22: одиночный extract keep оставлял
литерал «ФР.000.00.00.0-10» (токенизация только в intersect_specs).

Негатив (до фикса): одиночный keep → литерал, без [КОД].
Позитив: одиночный keep → [КОД], литералов нет; мульти keep → [КОД].
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TZ = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "tz_tool.py")
EX = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "extract_spec.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


samples = [p for p in sorted(glob.glob(os.path.join(ROOT, "references", "*", "*.docx")))
           if not os.path.basename(p).startswith("~$")]
code_re = re.compile(r"[А-Я]{2,}(?:\.[А-Я0-9]+)+-\d+")

# Без образцов проверять нечего → SKIP (exit 0), не регрессия.
if not samples:
    print(f"[SKIP] no samples under {os.path.join(ROOT, 'references')}")
    print("ИТОГ: SKIP (0/0)")
    sys.exit(0)


def extract(args):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, "-I", *args, "-o", out,
                        "--pii", "keep"], capture_output=True)
    if p.returncode:
        return None, p.stderr.decode("utf-8", "replace")[-200:]
    return json.load(open(out, encoding="utf-8")), ""


single, err = extract([EX, samples[0]])
run("single-keep-token", single is not None and
    "[КОД]" in json.dumps(single.get("title_block", []), ensure_ascii=False))
run("single-keep-no-literal", single is not None and
    not code_re.search(json.dumps(single.get("title_block", []), ensure_ascii=False)))

multi, err = extract([TZ, "extract", "--folder", os.path.dirname(samples[0])])
run("multi-keep-token", multi is not None and
    "[КОД]" in json.dumps(multi.get("title_block", []), ensure_ascii=False))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
