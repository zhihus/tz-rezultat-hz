# -*- coding: utf-8 -*-
"""Тест линт G13/G14/G15 (уроки сессии 2026-11-19, тех-ТЗ).

G13: шаги Дано/Когда/Тогда в итоговом черновике тех-ТЗ — FAIL
     (в ТЗ им не место; человеческая форма — Условие/Событие/Результат).
G14: отчётная форма «Система выполняет/сбрасывает…» — FAIL
     (декларативная задача разработчику: «должна быть…»).
G15: заголовки-идентификаторы обработчиков («ПериодПриИзменении») — FAIL.
Бизнес-ТЗ (spec.meta.doc_type ≠ тех) — G13/G14 НЕ применяются (в образцах
бизнеса «Система проверяет…» — легитимный стиль).
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts"))
import lint_draft  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="lint-g13-15-")
tech = os.path.join(work, "spec_tech.json")
json.dump({"meta": {"doc_type": "техническое ТЗ"}}, open(tech, "w", encoding="utf-8"))
biz = os.path.join(work, "spec_biz.json")
json.dump({"meta": {"doc_type": "бизнес-ТЗ"}, "glossary_terms": ["АРМ"]},
          open(biz, "w", encoding="utf-8"))


def lint(text, spec):
    p = os.path.join(work, "d.md")
    open(p, "w", encoding="utf-8").write(text)
    return lint_draft.lint(p, spec)


bad = ("### Событие: запись в регистре\n"
       "Дано: форма АРМ с выбранным месяцем\n"
       "Когда пользователь нажал кнопку\n"
       "Тогда регистр обновляется\n")
p = lint(bad, tech)
run("g13-dano-flagged", any(x.startswith("[G13]") for x in p))
p = lint("### Событие: сброс\nСистема сбрасывает ресурсы регистра\n", tech)
run("g14-report-verbs-flagged", any(x.startswith("[G14]") for x in p))
p = lint("### Событие: блокировка месяца\nУсловие: выбран незаблокированный месяц.\n"
         "Событие: нажата команда «Заблокировать период».\n"
         "Результат: запись должна быть добавлена в регистр.\n", tech)
run("clean-human-form-passes",
    not any(x.startswith(("[G13]", "[G14]")) for x in p))
p = lint("## ПериодПриИзменении\nТекст.\n", tech)
run("g15-handler-heading-flagged", any(x.startswith("[G15]") for x in p))
p = lint("## Изменение формы «Форма» объекта Обработка.рткX\nТекст.\n", tech)
run("g15-normal-heading-ok", not any(x.startswith("[G15]") for x in p))
# бизнес: Дано/Система-стиль не ловится (образцовый стиль)
p = lint("Система проверяет наличие записи в регистре.\nДано: краткое упоминание\n", biz)
run("business-style-not-flagged",
    not any(x.startswith(("[G13]", "[G14]")) for x in p))
# G1 глоссарий — ТОЛЬКО бизнес-ТЗ (урок 2026-11-20, sess_54d8495b: в тех-ТЗ
# глоссария нет, G1 сыпал ложными в тех-драфте)
tech_g = os.path.join(work, "spec_tech_g.json")
json.dump({"meta": {"doc_type": "техническое ТЗ"},
           "glossary_terms": ["АРМ"]}, open(tech_g, "w", encoding="utf-8"))
p = lint("## Раздел\nТермин АРМ упомянут в тексте тех-ТЗ.\n", tech_g)
run("g1-skipped-for-tech",
    not any(x.startswith("[G1]") for x in p))
# а в бизнес-ТЗ тот же пропуск — G1 срабатывает
p = lint("## Раздел\nТермин АРМ упомянут в тексте.\n", biz)
run("g1-still-fires-for-business", any(x.startswith("[G1]") for x in p))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
