# -*- coding: utf-8 -*-
"""Тест Б3: вложенные таблицы читаются ВЕЗДЕ в титуле, не только в
пустых строках.

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): заголовок шапки — во
вложенной таблице; c.text python-docx вложенные таблицы не читает →
текст «Техническое задание / на разработку / Заказчик…» потерян
(обход: подъём вложенной таблицы; урок: структуру смотреть ДО выбора
обхода, расплющивание разрушало макет).

Негатив (до фикса): ячейка с собственным текстом + вложенная таблица
→ текст вложенной таблицы теряется.
Позитив: текст вложенной таблицы попадает в строки титула; обычные
строки не меняются.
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


def _p(text, bold=False):
    el = OxmlElement("w:p")
    r = OxmlElement("w:r")
    if bold:
        rPr = OxmlElement("w:rPr")
        rPr.append(OxmlElement("w:b"))
        r.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    r.append(t)
    el.append(r)
    return el


def _tbl(rows):
    el = OxmlElement("w:tbl")
    pr = OxmlElement("w:tblPr")
    w = OxmlElement("w:tblW"); w.set(qn("w:type"), "dxa"); w.set(qn("w:w"), "9000")
    pr.append(w)
    el.append(pr)
    el.append(OxmlElement("w:tblGrid"))
    for row in rows:
        tr = OxmlElement("w:tr")
        for cell in row:
            tc = OxmlElement("w:tc")
            tc.append(cell)
            tr.append(tc)
        el.append(tr)
    return el


# титул: строка с собственным текстом + вложенная таблица в ячейке,
# ещё 3 строки для порога len(rows) >= 4
nested = _tbl([[_p("на разработку")], [_p("Порядок согласования")]])
outer = _tbl([
    [_p("Техническое задание"), nested],
    [_p("УТВЕРЖДАЮ"), _p("СОГЛАСОВАНО")],
    [_p("Генеральный директор"), _p("Директор")],
    [_p("И.И. Иванов"), _p("П.П. Петров")],
])

doc = Document()
doc.element.body.append(outer)
rows = extract_spec._title_sig_rows(doc, outer)
run("rows-extracted", rows is not None)
all_text = str(rows)
run("nested-text-present", "на разработку" in all_text
    and "Порядок согласования" in all_text)
run("plain-text-present", "Генеральный директор" in all_text)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
