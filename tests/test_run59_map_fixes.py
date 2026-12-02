# -*- coding: utf-8 -*-
"""Тест run-59 (Часть B): расширения check_map.

Подзадачи (по очереди, TEST FIRST):
1) G20 — качество backend.what: >12 слов ИЛИ начинается с «если/когда/при…»
   → [G20] FAIL; короткая именная фраза → PASS.
2) Форм-пути «Обработка.X.Форма.Y» в backend.target резолвятся по
   каталогу Forms/<Y> внутри объекта X (расширение первым).
3) G7 синоним==имя легитимен, когда подтверждён выгрузкой (синоним в XML
   равен имени) — «человеческий синоним» к таким объектам не требуется.
4) G7 синоним НЕ должен начинаться с префикса расширения (префикс — для
   имён) → FAIL; синоним МОЖЕТ заканчиваться постфиксом
   (spec.meta.naming.synonym_postfix) → PASS.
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


def _backend(what):
    """Минимально валидный backend-сценарий (Gherkin), только `what` —
   переменная. target «Документ.Заказ» не в выгрузке → G9 отдельно, но
   здесь проверяем только G20."""
    return {"trigger": "проведение", "what": what,
            "target": "Документ.Заказ",
            "scenario": ["Дано: документ создан",
                         "Когда: проведение",
                         "Тогда: документ проведён"]}


def _map(backend):
    return {"objects": [], "forms": [], "backend": backend,
            "decisions": [], "deps": []}


def _g20(what):
    """Проблемы G20 для backend с заданным what."""
    problems, _ = check_map.check_map(_map([_backend(what)]), {}, [], None)
    return [p for p in problems if "G20" in p]


# ── 2) Форм-пути «Обработка.X.Форма.Y» в backend.target ─────────────────
def _form_xml(name):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<Form {NS}><Name>{name}</Name></Form>\n')


def _build_form_config(tmp, forms):
    """cfe с Обработка.рткОтчёт и формами в DataProcessors/рткОтчёт/Forms/."""
    base = os.path.join(tmp, "cfe", "DataProcessors", "рткОтчёт", "Forms")
    os.makedirs(base, exist_ok=True)
    for f in forms:
        with open(os.path.join(base, f + ".xml"), "w", encoding="utf-8") as fh:
            fh.write(_form_xml(f))
    return [("ext", os.path.join(tmp, "cfe"))]


def _g9_for(target):
    """Проблемы G9 для backend.target = target (форм-путь)."""
    b = _backend("Отчёт по заказу")
    b["trigger"] = "форма"
    b["target"] = target
    problems, _ = check_map.check_map(_map([b]), {}, _FORM_CFG, None)
    return [p for p in problems if "G9" in p]


_FORM_TMP = tempfile.mkdtemp(prefix="run59_form_")
_FORM_CFG = _build_form_config(_FORM_TMP, ["ФормаОтчёта"])

run("form-path-pass",
    len(_g9_for("Обработка.рткОтчёт.Форма.ФормаОтчёта")) == 0)
run("form-path-missing-fail",
    len(_g9_for("Обработка.рткОтчёт.Форма.НетТакойФормы")) > 0)


# ── 3) G7 синоним==имя легитимен при подтверждении выгрузкой ────────────
def _obj_xml(kind_dir, tag, name, synonym):
    """XML объекта с Properties/Synonym (localname content).
    Реальная выгрузка Designer оборачивает объект в <MetaDataObject> —
    объект это ДЕТЬ root, не сам root (как в _config_lookup)."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<MetaDataObject {NS} xmlns:v8="http://www.1c.ru/v8">\n'
            f'  <{tag} {NS}>\n'
            f'    <Name>{name}</Name>\n'
            f'    <Properties>\n'
            f'      <Synonym><v8:item><v8:content>{synonym}</v8:content>'
            f'</v8:item></Synonym>\n'
            f'    </Properties>\n'
            f'  </{tag}>\n'
            f'</MetaDataObject>\n')


def _build_obj_config(tmp, kind_dir, tag, name, synonym):
    base = os.path.join(tmp, "cfe", kind_dir)
    os.makedirs(base, exist_ok=True)
    with open(os.path.join(base, name + ".xml"), "w", encoding="utf-8") as fh:
        fh.write(_obj_xml(kind_dir, tag, name, synonym))
    return [("ext", os.path.join(tmp, "cfe"))]


def _g7_syn(oid, syn, cfg):
    """Проблемы G7 для одного объекта (id=oid, synonym=syn)."""
    m = {"objects": [{"id": oid, "kind": "Документ", "status": "существующий",
                      "synonym": syn, "attrs": []}],
         "forms": [], "backend": [], "decisions": [], "deps": []}
    problems, _ = check_map.check_map(m, {}, cfg, None)
    return [p for p in problems if "G7" in p]


# выгрузка подтверждает: Synonym в XML == имени (Заказ == Заказ)
_SYN_CFG = _build_obj_config(tempfile.mkdtemp(prefix="run59_syn_"),
                             "Documents", "Document", "Заказ", "Заказ")
run("syn-eq-name-export-pass",
    len(_g7_syn("Заказ", "Заказ", _SYN_CFG)) == 0)
# выгрузка НЕ подтверждает: Synonym в XML != имени → FAIL
_SYN_CFG2 = _build_obj_config(tempfile.mkdtemp(prefix="run59_syn2_"),
                              "Documents", "Document", "Заказ", "Заказ клиента")
run("syn-eq-name-export-mismatch-fail",
    len(_g7_syn("Заказ", "Заказ", _SYN_CFG2)) > 0)
# объект не в выгрузке (новый) → syn==name всё равно FAIL
run("syn-eq-name-new-fail",
    len(_g7_syn("Заказ", "Заказ", [])) > 0)


# ── 4) G7 синоним: префикс → FAIL, постфикс (synonym_postfix) → PASS ──
def _g7_named(oid, syn, spec, prefix, cfg):
    """Проблемы G7 для одного объекта с заданным spec и prefix."""
    m = {"objects": [{"id": oid, "kind": "Документ", "status": "существующий",
                      "synonym": syn, "attrs": []}],
         "forms": [], "backend": [], "decisions": [], "deps": []}
    problems, _ = check_map.check_map(m, spec, cfg, prefix)
    return [p for p in problems if "G7" in p]


# синоним начинается с префикса → G7 FAIL (префикс — для имён, не синонимов)
run("syn-prefix-fail",
    len(_g7_named("Заказ", "ртк Заказ", {}, "ртк", [])) > 0)
# синоним заканчивается постфиксом (synonym_postfix) → PASS (не флагим)
_SPEC_POSTFIX = {"meta": {"naming": {"synonym_postfix": "(РТК)"}}}
run("syn-postfix-pass",
    len(_g7_named("Заказ", "Заказ (РТК)", _SPEC_POSTFIX, "ртк", [])) == 0)


# ── 1) G20: качество what ──────────────────────────────────────────────
run("g20-long-fail",
    len(_g20("Если сумма превысила лимит, провести документ и уведомить "
             "менеджера о превышении")) > 0)
run("g20-condition-fail",
    len(_g20("Если сумма превышает лимит, провести документ")) > 0)
run("g20-kogda-fail",
    len(_g20("Когда пользователь нажимает кнопку, рассчитать сумму")) > 0)
run("g20-pri-fail",
    len(_g20("При проведении документа обновить регистр")) > 0)
run("g20-short-pass",
    len(_g20("Проведение документа Заказ")) == 0)
run("g20-noun-pass",
    len(_g20("Расчёт суммы заказа")) == 0)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)