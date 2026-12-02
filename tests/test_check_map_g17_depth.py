# -*- coding: utf-8 -*-
"""Тест G17 «как устроен» (question-necessity-gate, 2026-11-22).

check_map: форма со статусом «доработка»/«существующая» и пустыми
elements+new_elements → FAIL (уровень «объект есть», не «как устроен»).
Пограничные кейсы: форма «новая» с пустым elements — PASS; объект
«доработка» с пустым attrs — PASS (заимствованный объект несёт только
НОВЫЕ реквизиты — легально, test_run59_p3_checkmap).

Негатив первым; all через check_map.check_map напрямую.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import check_map

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


BASE = {"scenarios": [], "decisions": [], "deps": []}

# 1) негатив: форма «доработка» без elements и new_elements → G17 FAIL
m = dict(BASE, forms=[{"owner": "Обработка.рткАРМ", "name": "Форма",
                       "status": "доработка",
                       "elements": [], "new_elements": []}])
problems, _ = check_map.check_map(m, {}, [], prefix="ртк")
run("form-no-elements-fail", any("G17" in p for p in problems))

# 2) позитив: форма «доработка» с элементами → нет G17
m2 = dict(BASE, forms=[{"owner": "Обработка.рткАРМ", "name": "Форма",
                        "status": "доработка",
                        "elements": ["поле «Период»"], "new_elements": []}])
problems2, _ = check_map.check_map(m2, {}, [], prefix="ртк")
run("form-with-elements-pass", not any("G17" in p for p in problems2))

# 3) позитив: форма «новая» с пустым elements → нет G17
m3 = dict(BASE, forms=[{"owner": "Обработка.рткНовоеАРМ", "name": "Форма",
                        "status": "новая",
                        "elements": [], "new_elements": []}])
problems3, _ = check_map.check_map(m3, {}, [], prefix="ртк")
run("new-form-empty-pass", not any("G17" in p for p in problems3))

# 4) позитив: объект «доработка» с пустым attrs → нет G17 (легально)
m4 = dict(BASE, objects=[{"id": "ПриходныйОрдер", "kind": "Документ",
                          "status": "доработка",
                          "synonym": "Приходный ордер", "attrs": []}])
problems4, _ = check_map.check_map(m4, {}, [], prefix="ртк")
run("object-empty-attrs-pass", not any("G17" in p for p in problems4))

# 5) негатив: форма «существующая» без элементов → G17 FAIL
m5 = dict(BASE, forms=[{"owner": "Обработка.рткАРМ", "name": "Форма",
                        "status": "существующая",
                        "elements": [], "new_elements": ["гиперссылка"]}])
# new_elements заполнен — должен PASS; проверяем элементы через второй кейс
problems5, _ = check_map.check_map(m5, {}, [], prefix="ртк")
run("existing-form-new-elements-pass", not any("G17" in p for p in problems5))

m6 = dict(BASE, forms=[{"owner": "Обработка.рткАРМ", "name": "Форма",
                        "status": "существующая",
                        "elements": [], "new_elements": []}])
problems6, _ = check_map.check_map(m6, {}, [], prefix="ртк")
run("existing-form-empty-fail", any("G17" in p for p in problems6))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
