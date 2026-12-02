# -*- coding: utf-8 -*-
"""Тест T4 (аудит Г5): compare_spec.py — атрибутированный дифф версий.

(1) новый образец с новым разделом → дифф содержит ровно его,
    атрибуция «добавлено образцом X» подтверждена src;
(2) элемент был в старой коллекции (variations.sections_src), но не в
    прежнем шаблоне → «изменение расчёта», не «новый образец»;
(3) идентичные входы → «изменений нет», код 0.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                      "scripts", "compare_spec.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _sec(title, src, level=1):
    return {"level": level, "title": title, "in_samples": len(src),
            "src": list(src), "page_break": False, "body": [],
            "children": []}


def _spec(samples, sections, sections_src=None):
    return {"meta": {"doc_type": "бизнес-ТЗ", "samples": list(samples)},
            "sections": list(sections),
            "variations": {"excluded_sections": sorted(sections_src or {}),
                           "sections_src": dict(sections_src or {}),
                           "tables": [], "notes": []}}


import json
import tempfile

W = tempfile.mkdtemp(prefix="cmp-")
A, B, C = "Старый_ТЗ_Х-V1.docx", "Старый_ТЗ_Х-V2.docx", "Новый_ТЗ_Х-V3.docx"

# --- (1) новый образец C принёс «Новый раздел»
old = _spec([A, B], [_sec("Общий раздел", [A, B]), _sec("Старый раздел", [A])])
new = _spec([A, B, C],
            [_sec("Общий раздел", [A, B]), _sec("Старый раздел", [A]),
             _sec("Новый раздел", [C])])
p_old, p_new = os.path.join(W, "old.json"), os.path.join(W, "new.json")
json.dump(old, open(p_old, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(new, open(p_new, "w", encoding="utf-8"), ensure_ascii=False)
out = os.path.join(W, "дифф_разделов.md")
p = subprocess.run([PY, "-I", SCRIPT, "--old", p_old, "--new", p_new,
                    "-o", out], capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
md = open(out, encoding="utf-8").read()
run("new-section-attributed",
    "Новый раздел" in md and C in md and "добавлено образцом" in md)
run("exactly-one-new-section",
    md.count("добавлено образцом") == 1)
run("not-attributed-to-old",
    A not in [ln for ln in md.splitlines() if "Новый раздел" in ln][0])

# --- (2) элемент был в старой коллекции (sections_src), не в шаблоне
old2 = _spec([A, B], [_sec("Общий раздел", [A, B])],
             sections_src={E_norm: [A]} if False else
             {"вариант старой коллекции": [A]})
new2 = _spec([A, B], [_sec("Общий раздел", [A, B]),
                      _sec("вариант старой коллекции", [A])])
p_old2 = os.path.join(W, "old2.json")
p_new2 = os.path.join(W, "new2.json")
json.dump(old2, open(p_old2, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(new2, open(p_new2, "w", encoding="utf-8"), ensure_ascii=False)
out2 = os.path.join(W, "дифф2.md")
p2 = subprocess.run([PY, "-I", SCRIPT, "--old", p_old2, "--new", p_new2,
                     "-o", out2], capture_output=True, text=True,
                    encoding="utf-8", errors="replace")
md2 = open(out2, encoding="utf-8").read()
run("recalc-not-new-sample",
    "изменение расчёта" in md2 and "добавлено образцом" not in md2)

# --- (3) идентичные входы → «изменений нет», код 0
p3 = os.path.join(W, "дифф3.md")
p3run = subprocess.run([PY, "-I", SCRIPT, "--old", p_old, "--new", p_old,
                        "-o", p3], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
md3 = open(p3, encoding="utf-8").read()
run("identical-no-changes", "изменений нет" in md3.lower())
run("identical-exit-0", p3run.returncode == 0)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
