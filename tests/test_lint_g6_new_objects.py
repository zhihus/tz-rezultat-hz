# -*- coding: utf-8 -*-
"""Тест lint G6 --map: объекты со статусом «новый» из obj-map.json не
сверяются с выгрузкой конфигурации (урок 2026-11-20, sess_54d8495b: новый
объект не в выгрузке по определению — G8 карты это уже гарантирует; G6
сыпал ложными на путях новых объектов).

Негатив: путь нового объекта в тех-драфте с config_paths → G6 FAIL.
Позитив: тот же драфт с --map (карта, объект «новый») → G6 молчит.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import lint_draft  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="g6map-")
md = os.path.join(work, "d.md")
open(md, "w", encoding="utf-8").write(
    "## Новые данные\n"
    "Измерения регистра Обработка.рткАРМПериод.Поле «Период» — слотами.\n"
    "Имя – Период, синоним – Период, тип – Дата.\n")

# выгрузка-минимум: cf без нашего объекта
cfg = os.path.join(work, "cf")
os.makedirs(cfg)
md_text = md  # noqa

spec = os.path.join(work, "spec.json")
json.dump({"meta": {"doc_type": "техническое ТЗ"}},
          open(spec, "w", encoding="utf-8"))

# карта: объект новый
mp = os.path.join(work, "obj-map.json")
json.dump({"objects": [{"id": "рткАРМПериод", "kind": "Регистр сведений",
                        "synonym": "Период", "status": "новый"}]},
          open(mp, "w", encoding="utf-8"))

no_cfg = lint_draft.lint(md, spec, config_paths=None)
run("no-config-no-g6", not any(x.startswith("[G6]") for x in no_cfg))

# config_paths указывает на пустую выгрузку: путь нового объекта → G6
empty = os.path.join(work, "cf2")
os.makedirs(os.path.join(empty, "Ext"))
p_no_map = lint_draft.lint(md, spec, config_paths=[("cfe", empty), ("cf", empty)])
# без карты G6 может ругаться (объект не найден) — это ПРЕЖНЕЕ поведение;
# фикс только в том, что с --map объект пропускается
p_map = lint_draft.lint(md, spec, config_paths=[("cfe", empty), ("cf", empty)],
                        map_path=mp)
run("map-skips-new-objects",
    any(x.startswith("[G6]") for x in p_no_map)
    and not any("рткАРМПериод" in x for x in p_map))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
