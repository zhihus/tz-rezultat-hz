# -*- coding: utf-8 -*-
"""Тест run-59 (Часть C): расширения lint_draft.

Подзадачи (по очереди, TEST FIRST):
1) ПВХ-обёртка: _config_lookup находит ПВХ объект в BOTH вариантах выгрузки —
   одиночный тег ChartOfCharacteristicType И обёртка
   MetaDataObject → ChartOfCharacteristicTypes (plural) → Properties/Name
   (как в реальных выгрузках Designer, напр. рткНастройки).
2) G19: «табличная часть X» / колонка, упомянутая в черновике, MUST быть в
   выгрузке (TabularSections/attributes/columns через _config_lookup);
   выдуманная → [G19] FAIL, существующая → PASS.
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


NS = 'xmlns="http://v8.1c.ru/8.3/MDClasses"'
NS8 = f'{NS} xmlns:v8="http://www.1c.ru/v8"'


# ── 1) ПВХ-обёртка: BOTH variants ───────────────────────────────────────
def _pvh_xml(tag, name):
    """XML ПВХ: MetaDataObject → <tag> → Properties/Name."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<MetaDataObject {NS8}>\n'
            f'  <{tag} {NS}>\n'
            f'    <Name>{name}</Name>\n'
            f'    <Properties>\n'
            f'      <Name>{name}</Name>\n'
            f'    </Properties>\n'
            f'  </{tag}>\n'
            f'</MetaDataObject>\n')


def _build_pvh_config(tmp, tag, name):
    """cfe с ChartsOfCharacteristicTypes/<name>.xml (обёртка или одиночный тег)."""
    base = os.path.join(tmp, "cfe", "ChartsOfCharacteristicTypes")
    os.makedirs(base, exist_ok=True)
    with open(os.path.join(base, name + ".xml"), "w", encoding="utf-8") as fh:
        fh.write(_pvh_xml(tag, name))
    return [("ext", os.path.join(tmp, "cfe"))]


# обёртка (plural) — реальный вариант Designer
_PVH_WRAP = _build_pvh_config(tempfile.mkdtemp(prefix="run59_pvh_wrap_"),
                              "ChartOfCharacteristicTypes", "рткНастройки")
run("pvh-wrapper-found",
    lint_draft._config_lookup(_PVH_WRAP, "ПланВидовХарактеристик.рткНастройки",
                              None) is not None)

# одиночный тег (singular) — тоже должен находиться
_PVH_SINGLE = _build_pvh_config(tempfile.mkdtemp(prefix="run59_pvh_single_"),
                                "ChartOfCharacteristicType", "рткНастройки")
run("pvh-single-found",
    lint_draft._config_lookup(_PVH_SINGLE, "ПланВидовХарактеристик.рткНастройки",
                              None) is not None)

# отсутствующий объект → None
_PVH_NONE = _build_pvh_config(tempfile.mkdtemp(prefix="run59_pvh_none_"),
                              "ChartOfCharacteristicTypes", "рткДругое")
run("pvh-missing-none",
    lint_draft._config_lookup(_PVH_NONE, "ПланВидовХарактеристик.рткНастройки",
                              None) is None)


# ── 2) G19: табличные части ─────────────────────────────────────────────
def _doc_xml(name, sections):
    """XML документа с TabularSections (Properties/Name + Synonym)."""
    sec = ""
    for s_name, s_syn in sections:
        syn = (f'<Synonym><v8:item><v8:content>{s_syn}</v8:content>'
               f'</v8:item></Synonym>' if s_syn else "")
        sec += (f"      <TabularSection>\n"
                f"        <Properties>\n"
                f"          <Name>{s_name}</Name>\n"
                f"          {syn}\n"
                f"        </Properties>\n"
                f"      </TabularSection>\n")
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<MetaDataObject {NS8}>\n'
            f'  <Document {NS}>\n'
            f'    <Name>{name}</Name>\n'
            f'    <ChildObjects>\n'
            f'{sec}'
            f'    </ChildObjects>\n'
            f'  </Document>\n'
            f'</MetaDataObject>\n')


def _build_doc_config(tmp, doc_name, sections):
    base = os.path.join(tmp, "cfe", "Documents")
    os.makedirs(base, exist_ok=True)
    with open(os.path.join(base, doc_name + ".xml"), "w", encoding="utf-8") as fh:
        fh.write(_doc_xml(doc_name, sections))
    return [("ext", os.path.join(tmp, "cfe"))]


def _g19(draft_text, cfg):
    """Проблемы G19 для черновика с заданным текстом."""
    work = tempfile.mkdtemp(prefix="run59_g19_")
    md = os.path.join(work, "d.md")
    with open(md, "w", encoding="utf-8") as fh:
        fh.write(draft_text)
    spec = os.path.join(work, "spec.json")
    with open(spec, "w", encoding="utf-8") as fh:
        fh.write('{"meta": {"doc_type": "техническое ТЗ"}}')
    return [p for p in lint_draft.lint(md, spec, config_paths=cfg)
            if "G19" in p]


# выгрузка: документ Заказ с табличной частью «Товары» (синоним «Товары
# упаковки») — выдуманная «По учёту» → FAIL, существующие → PASS.
_DOC_CFG = _build_doc_config(tempfile.mkdtemp(prefix="run59_doc_"),
                             "Заказ", [("Товары", "Товары упаковки")])

# выдуманная табличная часть → G19 FAIL
run("g19-invented-fail",
    len(_g19("Движения формируются по табличной части «По учёту».",
             _DOC_CFG)) > 0)
# существующая (имя) → PASS
run("g19-name-pass",
    len(_g19("Движения формируются по табличной части «Товары».",
             _DOC_CFG)) == 0)
# существующая (синоним) → PASS
run("g19-synonym-pass",
    len(_g19("Движения формируются по табличной части «Товары упаковки».",
             _DOC_CFG)) == 0)


fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)