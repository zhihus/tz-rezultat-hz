# -*- coding: utf-8 -*-
"""Тест Б1: extract_header_footer видит колонтитулы, обёрнутые в <w:sdt>.

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): подвал образцов тех-ТЗ
обёрнут в content control «Page Numbers» (<w:sdt>); python-docx
part.tables/part.paragraphs его не видят → footer=None → подвал исчез
из шаблона (обход: копии образцов с развёрнутым sdt).

Негатив (до фикса): footer с sdt-таблицей+sdt-абзацем → None.
Позитив: ячейки таблицы и абзац извлечены; обычные (без sdt) — как раньше.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import extract_spec

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _p(text):
    el = OxmlElement("w:p")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = text
    r.append(t)
    el.append(r)
    return el


def _tbl(rows):
    el = OxmlElement("w:tbl")
    for row in rows:
        tr = OxmlElement("w:tr")
        for cell in row:
            tc = OxmlElement("w:tc")
            tc.append(_p(cell))
            tr.append(tc)
        el.append(tr)
    return el


doc = Document()
sec = doc.sections[0]
ftr_el = sec.footer._element
# обычный абзац + sdt (таблица + абзац внутри)
ftr_el.append(_p("обычный"))
sdt = OxmlElement("w:sdt")
pr = OxmlElement("w:sdtPr"); pr.append(OxmlElement("w:docPartObj"))
sdt.append(pr)
cont = OxmlElement("w:sdtContent")
cont.append(_tbl([["подвал-ячейка"]]))
cont.append(_p("стр-ца из sdt"))
sdt.append(cont)
ftr_el.append(sdt)

hf = extract_spec.extract_header_footer(sec)
f = hf.get("footer") or {}
run("footer-not-none", hf.get("footer") is not None)
run("sdt-table-cells", any("подвал-ячейка" in " ".join(r) for r in f.get("cells", [])))
run("sdt-paragraph", any("стр-ца" in p for p in f.get("paras", [])))
run("plain-paragraph", any("обычный" in p for p in f.get("paras", [])))

# пустой колонтитул без sdt → None (регресс прежнего поведения)
doc2 = Document()
hf2 = extract_spec.extract_header_footer(doc2.sections[0])
run("empty-footer-none", (hf2.get("footer") is None))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
