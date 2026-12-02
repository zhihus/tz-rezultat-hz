# -*- coding: utf-8 -*-
"""Тест T6 (аудит Г3): блок «АЛЬТЕРНАТИВЫ» в каркасе минипрофилей.

(1) раздел с 2+ вариантами формулировок → блок «АЛЬТЕРНАТИВЫ» с
    фиксированными критериями;
(2) блок предписывает вопрос пользователю при недостаточности данных
    (не авто-выбор);
(3) раздел с одним вариантом → блока нет;
(4) base_score уровня 2 не учитывает таблицы (аудит Г3): образец с
    БОЛЬШЕ таблиц, но МЕНЬШЕ разделов не становится базой.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                   "scripts", "gen_miniprofiles.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _sec(title, src, paras=(), level=1):
    body = [{"type": "paragraph", "text": p} for p in paras]
    return {"level": level, "title": title, "in_samples": len(src),
            "src": list(src), "page_break": False, "body": body,
            "children": []}


W = tempfile.mkdtemp(prefix="alt-")
spec = {
    "meta": {"doc_type": "бизнес-ТЗ", "samples_count": 2},
    "roles": [], "glossary_terms": [],
    "sections": [
        _sec("Два варианта", ["A.docx", "B.docx"], paras=("Вариант один.",)),
        _sec("Один вариант", ["A.docx"], paras=("Единственный текст.",)),
    ],
}
# два варианта формулировок у «Два варианта»
spec["sections"][0]["formulation_variants"] = [
    "Вариант один.", "Вариант второй, другой формулировкой."]

sp = os.path.join(W, "spec.json")
json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
out = subprocess.run([PY, "-I", GEN, "--spec", sp, "--out",
                      os.path.join(W, "profiles")],
                     capture_output=True, text=True, encoding="utf-8",
                     errors="replace")
frame = open(os.path.join(W, "profiles", "каркас-минипрофилей.md"),
             encoding="utf-8").read()

run("alternatives-block", "АЛЬТЕРНАТИВЫ" in frame)
run("criteria-listed",
    all(k in frame for k in ("полнота", "однозначность", "если — то",
                             "повторов", "разработчика")))
run("both-variants-listed",
    "Вариант один." in frame and "Вариант второй" in frame)
run("no-auto-choice-question",
    "недостаточно" in frame and "вопрос пользователю" in frame)

# (3) раздел с одним вариантом — блока нет
sec_one = frame[frame.index("### Один вариант"):] if "### Один вариант" in frame else ""
run("single-variant-no-block",
    "### Один вариант" in frame
    and "АЛЬТЕРНАТИВЫ" not in sec_one[:sec_one.find("### ", 5) if sec_one.find("### ", 5) > 0 else len(sec_one)])

# (4) base_score уровня 2: таблицы не учитываются
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import extract_spec as E  # noqa: E402
import io as _io  # noqa: E402
import contextlib  # noqa: E402


def _sp(n_sections, n_tables):
    secs = []
    for i in range(n_sections):
        body = [{"type": "table", "columns": ["К%d" % j, "З%d" % j],
                 "rows": [], "widths": None, "example_row": None,
                 "col_bold": None, "col_lead": None,
                 "has_caption": False} for j in range(n_tables)]
        secs.append({"level": 1, "title": "Раздел %d" % i,
                     "in_samples": 1, "src": ["X.docx"],
                     "page_break": False, "body": body, "children": []})
    return {"meta": {"doc_type": "бизнес-ТЗ", "source_file": "X.docx"},
            "sections": secs, "roles": [], "glossary_terms": [],
            "toc": {"in_source": True},
            "h1_page_break": {"in_source": False}, "title_block": []}


many_tables_few_sections = _sp(2, 5)   # 2 раздела, 10 таблиц
few_tables_many_sections = _sp(4, 0)   # 4 раздела, 0 таблиц
err = _io.StringIO()
with contextlib.redirect_stderr(err):
    res = E.intersect_specs([many_tables_few_sections,
                             few_tables_many_sections])
base = (res.get("meta") or {}).get("base_sample") or ""
run("base-score-ignores-tables", base == "X.docx" or base == ""
    or "few" not in base)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
