# -*- coding: utf-8 -*-
"""Тест Б6: G12 сбрасывает секцию «Событие» на заголовке ЛЮБОГО уровня,
включая H1 (regex ^(#{1,4}) вместо #{2,4}).

Дефект 2026-11-21 (прогон ФР.000.00.00.0-62): после H2-секции «Событие: …»
заголовок H1 «# Создать новые роли» не сбрасывал трекер → строка
«Имя – Администратор» в разделе новых ролей ловилась ложным G12
(обход: склейка строки, отклонение от формы ваншота).

Негатив (до фикса): H1 после «Событие» → ложный G12.
Позитив: «имя – …» внутри «Событие» по-прежнему ловится.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import lint_draft

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


MD_FALSE = """## Формы

### Событие: ПриСозданииНаСервере

описание события

# Создать новые роли

Имя – Администратор
"""

work = tempfile.mkdtemp(prefix="g12-")
md = os.path.join(work, "diff.md")
sp = os.path.join(work, "spec.json")
import json
json.dump({"meta": {"doc_type": "техническое ТЗ"}}, open(sp, "w", encoding="utf-8"))
open(md, "w", encoding="utf-8").write(MD_FALSE)
problems = lint_draft.lint(md, sp)
run("h1-resets", not any("G12" in p for p in problems))

MD_TRUE = """## Формы

### Событие: ПриСозданииНаСервере

Имя – Администратор
"""
open(md, "w", encoding="utf-8").write(MD_TRUE)
problems2 = lint_draft.lint(md, sp)
run("in-event-still-caught", any("G12" in p for p in problems2))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
