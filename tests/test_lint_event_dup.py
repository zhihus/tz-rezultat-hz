# -*- coding: utf-8 -*-
"""Тест lint G12: пары «имя – …, синоним – …» в секциях Событие.

Негатив (до фикса): lint молчит → правило не ловит дубль описания
элемента формы в событии (дефект итога -62_V5).
Позитив: событие без пар «имя/синоним» → чисто; в разделе форм пары
законны — G12 там НЕ срабатывает.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import lint_draft  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="lint-g12-")
spec_path = os.path.join(work, "spec.json")
json.dump({}, open(spec_path, "w", encoding="utf-8"))

# негатив: в событии повторены пары «имя/синоним» из раздела форм
draft_dup = os.path.join(work, "dup.md")
open(draft_dup, "w", encoding="utf-8").write(
    "## Изменение формы «Форма» объекта Обработка.рткX\n"
    "имя – ОткрытьМесяцДляКорректировки,\n"
    "синоним – Открыть месяц для корректировки,\n"
    "действие – открывает форму выбора.\n"
    "\n"
    "### Событие: открытие закрытого месяца для корректировки (форма)\n"
    "Дано: форма АРМ с выбранным месяцем\n"
    "имя – ОткрытьМесяцДляКорректировки,\n"
    "синоним – Открыть месяц для корректировки,\n"
    "Когда пользователь нажал гиперссылку\n")
p = lint_draft.lint(draft_dup, spec_path)
g12 = [x for x in p if x.startswith("[G12]")]
run("event-dup-flagged", len(g12) >= 1)

# позитив 1: событие без пар — чисто
draft_ok = os.path.join(work, "ok.md")
open(draft_ok, "w", encoding="utf-8").write(
    "### Событие: открытие закрытого месяца (форма)\n"
    "Дано: форма АРМ с выбранным месяцем\n"
    "Когда пользователь нажал гиперссылку\n"
    "Тогда система сбрасывает ресурсы регистра\n")
p2 = lint_draft.lint(draft_ok, spec_path)
run("event-clean-passes", not any(x.startswith("[G12]") for x in p2))

# позитив 2: пары в разделе форм (не Событие) — законны
form_only = os.path.join(work, "form.md")
open(form_only, "w", encoding="utf-8").write(
    open(draft_dup, encoding="utf-8").read().replace(
    "### Событие: открытие закрытого месяца для корректировки (форма)\nДано: форма АРМ с выбранным месяцем\n",
    "## Изменение формы «ФормаВыбора» объекта Обработка.рткX\n"))
p3 = lint_draft.lint(form_only, spec_path)
run("form-section-pairs-ok", not any(x.startswith("[G12]") for x in p3))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
