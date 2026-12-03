# -*- coding: utf-8 -*-
"""Тест naming-convention (naming-and-emphasis-universal, 2026-11-22).

Конвенция имён выводится из данных (naming-and-emphasis-universal):
1) cfe с owned-объектами рткХ/рткУ → spec.meta.naming.prefix = «ртк»;
2) объекты без общего префикса → null;
3) G7: naming=«ртк» без --prefix → FAIL на новом объекте без «ртк»;
4) G7: naming=null и без --prefix → префиксных FAIL нет (поиск G8 остаётся).

Негативы первыми; check_map напрямую.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import check_map
import extract_spec

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


NS = 'xmlns="http://v8.1c.ru/8.3/MDClasses"'


def make_cfe(root, names, owned=True):
    d = os.path.join(root, "cfe", "Documents")
    os.makedirs(d, exist_ok=True)
    for n in names:
        body = (f"<ObjectBelonging>{'Adopted' if not owned else 'Owned'}</ObjectBelonging>"
                if not owned else "<ObjectBelonging>Owned</ObjectBelonging>")
        open(os.path.join(d, n + ".xml"), "w", encoding="utf-8").write(
            f"<?xml version='1.0'?>\n<MetaDataObject {NS}><Document {NS}><Properties>{body}"
            f"<Name>{n}</Name></Properties></Document></MetaDataObject>")
    return os.path.join(root, "cfe")


root = tempfile.mkdtemp()
cfe1 = make_cfe(root, ["рткСостояние", "рткНастройка"])

# 1) вывод префикса из cfe
naming = extract_spec._derive_naming([("ext", cfe1)])
run("derive-prefix-from-cfe", naming and naming.get("prefix") == "ртк")

# 2) без общего префикса → null
root2 = tempfile.mkdtemp()
cfe2 = make_cfe(root2, ["РткСостояние", "КкНастройка"])
naming2 = extract_spec._derive_naming([("ext", cfe2)])
run("no-common-prefix-null", naming2 is None or not naming2.get("prefix"))

# 3) G7: naming=«ртк» без --prefix → FAIL на новом объекте без «ртк»
spec3 = {"meta": {"naming": {"prefix": "ртк", "role_pattern": None}}}
m3 = {"objects": [{"id": "НовоеАРМ", "kind": "Обработка", "status": "новый",
                   "synonym": "Новое АРМ", "attrs": []}],
      "scenarios": [], "decisions": [], "deps": []}
problems3, _ = check_map.check_map(m3, spec3, [], prefix=None)
run("g7-uses-spec-naming", any("G7" in p and "префикс" in p for p in problems3))

# 4) G7: naming=null и без --prefix → префиксных FAIL нет
spec4 = {"meta": {"naming": None}}
m4 = {"objects": [{"id": "НовоеАРМ", "kind": "Обработка", "status": "новый",
                   "synonym": "Новое АРМ", "attrs": []}],
      "scenarios": [], "decisions": [], "deps": []}
problems4, _ = check_map.check_map(m4, spec4, [], prefix=None)
run("no-naming-no-prefix-skip",
    not any("G7" in p and "префикс" in p for p in problems4))

# 5) пограничный: --prefix перекрывает naming
problems5, _ = check_map.check_map(m3, spec3, [], prefix="кк")
run("explicit-prefix-overrides",
    any("G7" in p and "префикс" in p for p in problems5))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
