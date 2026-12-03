# -*- coding: utf-8 -*-
"""Тест plan_sections: порядок H1 — канон, подтверждённый живым прогоном
V9 (урок 2026-11-19, прогон sess_88348280).

Порядок заголовков в образцах («бизнес-логика» вторым) — ОБЁРТКА: второй
раздел образцов — повествовательный ОБЗОР процесса глазами пользователя,
а сценарии/алгоритмы в -10 живут в отдельном разделе ПОСЛЕ «Новых
объектов». Канон порядка СОДЕРЖАНИЯ: источник → новые объекты → новые
данные → формы → бизнес-логика (сценарии У/С/А/Р внутри неё) → роли →
ограничения (совпадает с final_gate F10/F11).

Негатив: план ставит бизнес-логику второй (по заголовкам образцов).
Позитив: источник → объекты → данные → формы → бизнес-логика; события
(backend карты) живут ВНУТРИ бизнес-логики.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLAN = os.path.join(ROOT, "конвейер", "plan_sections.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="plan-order-")
spec = {"sections": [
    {"level": 1, "title": "Источник информации для написания ТЗ"},
    {"level": 1, "title": "Описание бизнес-логики"},
    {"level": 1, "title": "Описание добавления новых объектов системы"},
    {"level": 1, "title": "Описание добавления новых данных в существующие объекты системы"},
    {"level": 1, "title": "Описание изменения существующих форм объектов"},
    {"level": 1, "title": "Описание новых ролей"},
    {"level": 1, "title": "Описание ограничений и рисков"},
]}
m = {"objects": [{"kind": "Регистр сведений", "synonym": "Р", "id": "рткР",
                  "status": "новый"}], "forms": [], "backend": [
    {"what": "расчёт данных", "trigger": "форма"}]}
sp = os.path.join(work, "spec.json")
mp = os.path.join(work, "map.json")
json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
out = os.path.join(work, "out")
r = subprocess.run([sys.executable, PLAN, "--map", mp, "--spec", sp,
                    "--out", out], capture_output=True)
plan = json.load(open(os.path.join(out, "plan.json"), encoding="utf-8"))
titles = [e["title"] for e in plan]

def idx(frag):
    return titles.index([t for t in titles if frag in t][0])

run("plan-built", r.returncode == 0 and len(titles) == 7)
run("source-first", titles[0].startswith("Источник"))
run("objects-before-data-before-forms-before-logic",
    idx("новых объектов") < idx("новых данных")
    < idx("форм объектов") < idx("бизнес-логики"))
run("logic-not-second", idx("бизнес-логики") == 4)
# события — внутри бизнес-логики, не отдельным разделом
bl = next(e for e in plan if e["title"].startswith("Описание бизнес-логики"))
run("events-inside-business-logic",
    any(b.get("kind") == "h2" and "Событие" in b.get("title", "")
        for b in bl["body"]))
# новый объект — слот заполнения в разделе объектов (ранг 1)
ob = next(e for e in plan if "новых объектов" in e["title"])
run("new-object-slot-in-objects-section",
    any("Регистр сведений" in b.get("text", "") for b in ob["body"]))

# универсальность регэкспов на чужих/коварных заголовках (любой проект)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import plan_sections as PS  # noqa: E402
run("kontrol-not-roles",  # «контрОЛь» не должен ловиться как «роли»
    PS._rank("Контроль над документом", 0) >= 10)
run("information-not-forms",  # «инфОрмации» не должен ловиться как «формы»
    PS._rank("Сведения информационного обмена", 0) >= 10)
run("formulirovki-not-forms",  # «формулировки» не «формы»
    PS._rank("Формулировки требований", 0) >= 10)
run("roles-still-matched", PS._rank("Описание новых ролей", 0) == 5)
run("forms-still-matched",
    PS._rank("Описание изменения существующих форм объектов", 0) == 3)
run("logic-rank-4",
    PS._rank("Описание бизнес-логики", 0) == 4)
run("limits-still-matched",
    PS._rank("Описание ограничений и рисков", 0) == 6)
run("cheaz-titles-fallback",  # чужая структура — ранг 10, порядок spec
    PS._rank("Цели и задачи разработки", 0) >= 10
    and PS._rank("Требования к разработке", 0) >= 10)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
