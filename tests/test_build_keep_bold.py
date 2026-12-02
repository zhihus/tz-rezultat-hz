# -*- coding: utf-8 -*-
"""Тест Б4: pii=keep не ретокенизируется в ветке cells_rich колонтитулов.

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): после substitute_keep
текст ячеек прогонялся через to_placeholder → токен и строка-пример
возвращались, реальное значение терялось; жирность шапки тоже терялась
(обход: инъекция колонтитулов без cells_rich).

Негатив (до фикса): keep-режим, cells_rich с реальным значением и
bold=True → в собранном документе токен «[НАИМЕНОВАНИЕ …» и пример.
Позитив: реальное значение сохранено, жирность сохранена.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "build_from_spec.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

from docx import Document

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="b4-keep-")
spec = {
    "meta": {"pii_mode": "keep"},
    "fonts": {},
    "page": {"width_emu": 7560000, "height_emu": 10692000,
             "margin_left_emu": 900000, "margin_right_emu": 900000,
             "margin_top_emu": 900000, "margin_bottom_emu": 900000,
             "header_distance_emu": 500000, "footer_distance_emu": 500000},
    "header_footer": {
        "header": {
            "cells": [["x"]],
            "cells_rich": [[[["Техническое задание: ООО «Ромашка»", True]]]],
        }
    },
    "title_block": [],
    "sections": [],
    "styles": {},
}
sp = os.path.join(work, "spec.json")
out = os.path.join(work, "out.docx")
with open(sp, "w", encoding="utf-8") as fh:
    json.dump(spec, fh, ensure_ascii=False)

r = subprocess.run([PY, "-I", BS, sp, "-o", out],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
if r.returncode != 0:
    print(r.stdout, r.stderr)
doc = Document(out)
texts = [p.text for p in doc.sections[0].header.paragraphs]
for t in doc.sections[0].header.tables:
    for row in t.rows:
        for c in row.cells:
            texts += [p.text for p in c.paragraphs]
joined = "\n".join(texts)
run("real-value-kept", "Ромашка»" in joined or "ООО «Ромашка»" in joined)
run("no-token-returned", "[НАИМЕНОВАНИЕ" not in joined)
run("no-example-line", "пример:" not in joined)
run("bold-kept", any(p.runs and all(rr.font.bold for rr in p.runs if rr.text.strip())
                     and "Ромашка" in p.text
                     for tb in doc.sections[0].header.tables
                     for row in tb.rows for c in row.cells
                     for p in c.paragraphs))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
