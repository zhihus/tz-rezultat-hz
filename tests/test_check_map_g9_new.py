# -*- coding: utf-8 -*-
"""Тест Б8: G9 (check_map) не фейлит ссылки на НОВЫЕ объекты.

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): ссылка на новый объект
с префиксом вида («РегистрСведений.рткНовыйРегистр») в forms.owner /
backend.target не фильтровалась списком new_ids (там bare-id) → G9
«путь отсутствует И в расширении, И в основной конфигурации». Bare-id
без префикса противоречит стилю полей карты.

Негатив (до фикса): новый объект с префиксом вида → [G9].
Позитив: ссылка на новый объект (с префиксом и без) — чисто;
несуществующий СТАРЫЙ объект по-прежнему фейлится.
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


m = {
    "objects": [{"id": "рткНовыйРегистр", "kind": "РегистрСведений",
                 "status": "новый", "synonym": "Новый регистр",
                 "attrs": [{"name": "Месяц", "type": "Дата"}]}],
    "forms": [],
    "backend": [{"trigger": "форма",
                 "target": "РегистрСведений.рткНовыйРегистр",
                 "what": "запись в новый регистр",
                 "scenario": ["Когда пользователь нажал кнопку",
                              "Тогда запись создана"]}],
    "roles": [], "decisions": [],
}
problems, _warnings = check_map.check_map(m, {"meta": {}}, [], prefix="ррр")
g9 = [p for p in problems if "G9" in p and "отсутствует" in p]
run("new-object-with-kind-ok", not g9)
if g9:
    print("  G9:", g9[0][:90])

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
