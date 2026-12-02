# -*- coding: utf-8 -*-
"""Тест P3 (D5/D6, прогон -59):
1) заимствованный объект («доработка», есть в основной конфигурации,
   в расширении Adopted → имени без «ртк») не должен получать G7 FAIL
   о префиксе;
2) вид ПланВидовХарактеристик (ПВХ) должен быть валиден: lookup находит
   объект, G8/G9 «не найден» нет.

Негатив (до фикса): G7 FAIL на заимствованном; G8 «не найден» на ПВХ.
Позитив: оба PASS.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import check_map

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


NS = 'xmlns="http://v8.1c.ru/8.3/MDClasses"'


def make_config(root):
    """Мини-выгрузка Designer XML: cf — основной объект; cfe — Adopted."""
    cf = os.path.join(root, "cf"); cfe = os.path.join(root, "cfe")
    os.makedirs(os.path.join(cf, "Documents")); os.makedirs(os.path.join(cfe, "Documents"))
    os.makedirs(os.path.join(cf, "ChartsOfCharacteristicTypes"))
    open(os.path.join(cf, "Documents", "ПриходныйОрдерНаТовары.xml"), "w",
         encoding="utf-8").write(f"<?xml version='1.0'?>\n<MetaDataObject {NS}><Document {NS}/></MetaDataObject>")
    open(os.path.join(cf, "ChartsOfCharacteristicTypes", "рткНастройки.xml"), "w",
         encoding="utf-8").write(f"<?xml version='1.0'?>\n<MetaDataObject {NS}><ChartOfCharacteristicType {NS}/></MetaDataObject>")
    open(os.path.join(cfe, "Documents", "ПриходныйОрдерНаТовары.xml"), "w",
         encoding="utf-8").write(
        f"<?xml version='1.0'?>\n<MetaDataObject {NS}><Document {NS}><Properties>"
        f"<ObjectBelonging>Adopted</ObjectBelonging></Properties></Document></MetaDataObject>")


root = tempfile.mkdtemp()
make_config(root)
config_paths = [("cfe", os.path.join(root, "cfe")), ("cf", os.path.join(root, "cf"))]

# 1) заимствованный объект «доработка» без префикса — не G7 FAIL
m = {"objects": [
    {"id": "ПриходныйОрдерНаТовары", "kind": "Документ", "status": "доработка",
     "synonym": "Приходный ордер на товары", "attrs": []},
], "scenarios": [], "decisions": [], "deps": []}
problems, _warn = check_map.check_map(m, {}, config_paths, prefix="ртк")
run("adopted-no-prefix-fail", not any("G7" in p and "ПриходныйОрдер" in p and "префикса" in p for p in problems))

# 2) ПВХ-зависимость валидна
m2 = {"objects": [
    {"id": "ПриходныйОрдерНаТовары", "kind": "Документ", "status": "доработка",
     "synonym": "Приходный ордер на товары", "attrs": []},
], "scenarios": [], "decisions": [],
      "deps": [{"from": "ПриходныйОрдерНаТовары",
                "to": "ПланВидовХарактеристик.рткНастройки"}]}
problems2, _warn2 = check_map.check_map(m2, {}, config_paths, prefix="ртк")
run("pvh-dep-ok", not any("рткНастройки" in p and ("G9" in p or "G8" in p)
                          for p in problems2))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
