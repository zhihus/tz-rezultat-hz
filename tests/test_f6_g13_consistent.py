# -*- coding: utf-8 -*-
"""Тест Б7: F6 (final_gate) и G13 (lint) признают ОДИН формат сценариев.

Дефект 2026-11-21: F6 требовал подстрок «Когда»/«Тогда» в DOCX, а G13
запрещает строки, начинающиеся с них; формат O5u (блоки
Условие/Событие/Алгоритм/Результат) F6 не признавал — модель искажала
формулировки («… . Когда … . Тогда …» внутри строки), чтобы обойти
оба гейта.

Негатив (до фикса): документ O5u проходит G13, но фейлится F6
(«шаги Дано/Когда/Тогда отсутствуют»).
Позитив: O5u проходит F6; формат G13 не трогается (логика в lint,
отдельно не проверяем — G13 регрессируют его собственные тесты).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

from docx import Document
import final_gate

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


O5U_LINES = ["Приложение к ТЗ ФР.000.00.00.0-00",
             "Условие: пользователь меняет дату",
             "Событие: ПриИзменении",
             "Алгоритм: пересчитать сумму",
             "Результат: сумма обновлена"]

work = tempfile.mkdtemp(prefix="b7-")
docx = os.path.join(work, "final.docx")
d = Document()
for ln in O5U_LINES:
    d.add_paragraph(ln)
d.save(docx)

m = {"objects": [], "backend": [{"scenario": "смена даты"}]}
problems = final_gate._f_checks(docx, {"meta": {}}, "\n".join(O5U_LINES), m)
f6 = [p for p in problems if "F6" in p]
run("f6-accepts-o5u", not f6)
if f6:
    print("  F6:", f6[0][:100])

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
