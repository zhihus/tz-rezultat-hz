# -*- coding: utf-8 -*-
"""Тест P2 (D9, прогон -59): lint ловит квадратные скобки в теле
черновика ДО рендера — «[X]» превращались в плейсхолдеры DOCX и ловились
только final_gate в конце (полный перегон).

Разрешённые конструкции (решение конфликта P2↔A6):
- подписи рисунков «Рисунок - N …» и ссылки «(Рисунок - N)»;
- inline-пометки «[уточнить по конфигурации: …]»;
- токены [КОД] / [ВЕРСИЯ].

Негатив: «Паллет [УЛ] обнаружен» → FAIL с номером строки.
Позитив: разрешённые конструкции → PASS.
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


def lint(text):
    d = tempfile.mkdtemp()
    md = os.path.join(d, "draft.md")
    open(md, "w", encoding="utf-8").write(text)
    spec = os.path.join(d, "spec.json")
    open(spec, "w", encoding="utf-8").write("{}")
    problems = lint_draft.lint(md, spec)
    return problems


bad = lint("# Обработка\n\n1. Система выдаёт сообщение\n"
           "«Паллет [УЛ] обнаружен в ячейке».\n")
run("bracket-fail", any("[G16]" in p and "[УЛ]" in p for p in bad))
run("bracket-line", any("строка " in p and any(ch.isdigit() for ch in p) for p in bad))

ok = lint("# Обработка\n\n1. Система выдаёт сообщение «Паллет обнаружен».\n\n"
          "Рисунок - 3 Форма подбора\n\n"
          "Ссылка на схему (Рисунок - 3).\n\n"
          "Счётчик — [уточнить по конфигурации: тип счётчика].\n\n"
          "Шаблон имени: Заказчик_ТЗ_[КОД]_V[ВЕРСИЯ].\n")
run("allowed-pass", ok == [] or all("G16" not in p for p in ok))

fails = [n for n, ok2 in results if not ok2]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
