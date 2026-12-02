# -*- coding: utf-8 -*-
"""Тест final_gate F10: раздел «Источник» не считается первым
упоминанием (урок V9, живой прогон 2026-11-19, прескипция №4).

Негатив (до фикса): дословное описание доработки в «Источник» всегда
упоминает новый объект → F10 срабатывает ложным предупреждением.
Позитив: упоминание только в «Источник» — F10 молчит; объект, впервые
упомянутый лишь в бизнес-логике (ранг 4), — F10 срабатывает по-прежнему.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
from docx import Document  # noqa: E402
import final_gate  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def build_docx(path, body_by_sec):
    doc = Document()
    for title, paras in body_by_sec:
        doc.add_paragraph(title, style="Heading 1")
        for t in paras:
            doc.add_paragraph(t)
    doc.save(path)


def f10_flags(docx, plan):
    spec = {"sections": [{"level": 1, "title": t} for t, _ in plan_titles]}
    probs = final_gate._f_checks(docx, spec, "", m, plan=plan)
    return [p for p in probs if p.startswith("[F10]")]


plan_titles = [("Источник информации для написания ТЗ", 0),
               ("Описание добавления новых объектов системы", 1),
               ("Описание бизнес-логики", 4)]
plan = [{"level": 1, "title": t, "rank": r, "body": []}
        for t, r in plan_titles]

work = tempfile.mkdtemp(prefix="f10-")
m = {"objects": [{"kind": "Регистр сведений",
                  "id": "рткЗаблокированныеМесяцы", "synonym": "Регистр",
                  "status": "новый"}]}

# позитив: объект упомянут в «Источник» (дословная доработка) И в разделе
# создания — F10 молчит
d1 = os.path.join(work, "a.docx")
build_docx(d1, [("Источник информации для написания ТЗ",
                 ["Создать регистр рткЗаблокированныеМесяцы с измерением"]),
                ("Описание добавления новых объектов системы",
                 ["Добавить регистр рткЗаблокированныеМесяцы: измерение Период"]),
                ("Описание бизнес-логики", ["Событие: запись в регистр."])])
run("source-mention-not-flagged", f10_flags(d1, plan) == [])

# негатив: объект только в бизнес-логике — F10 работает
d2 = os.path.join(work, "b.docx")
build_docx(d2, [("Источник информации для написания ТЗ", ["Прочее."]),
                ("Описание добавления новых объектов системы", ["Слот."]),
                ("Описание бизнес-логики",
                 ["Событие: запись в рткЗаблокированныеМесяцы."])])
run("logic-only-still-flagged", len(f10_flags(d2, plan)) == 1)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
