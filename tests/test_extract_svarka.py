# -*- coding: utf-8 -*-
"""Тест T3 (аудит Г2): сверка похожих сигнатур и разводка одноимённых.

(1) «Источники для разработки» vs «Источник информации» → [СВЕРКА].
(2) merge из synonyms.json → детерминированный spec, [СВЕРКА] пуст.
(3) insufficient → обе сигнатуры в variations.
(4) одинаковый заголовок с разными таблицами → [РАЗВОДКА].
(5) лексически далёкие сигнатуры → пар нет ([СВЕРКА] пуст).
"""
import contextlib
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import extract_spec as E  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _sec(title, level=1, tables=(), paras=()):
    """Минимальная секция в формате extract_one."""
    body = []
    for cols, rows in tables:
        body.append({"type": "table", "columns": list(cols), "rows": list(rows),
                     "widths": None, "example_row": None, "col_bold": None,
                     "col_lead": None, "has_caption": False})
    for p in paras:
        body.append({"type": "paragraph", "text": p})
    return {"level": level, "title": title, "in_samples": 1,
            "page_break": False, "body": body, "children": []}


def _spec(*sections, name="X.docx"):
    return {"meta": {"doc_type": "бизнес-ТЗ", "source_file": name},
            "sections": list(sections), "roles": [], "glossary_terms": [],
            "toc": {"in_source": True}, "h1_page_break": {"in_source": False},
            "title_block": []}


W = tempfile.mkdtemp(prefix="svarka-")

# --- (1) [СВЕРКА]: похожие необщие сигнатуры
# D7 (прогон -59): кандидаты — та же тема-родитель (номер «6.1/6.2»),
# высокая лексическая близость; пары РАЗНЫХ родительских разделов и
# сходство 0.5–0.6 больше не кандидаты
a = _spec(_sec("Общие положения"), _sec("6.1 Источник информации о процессах",
                                       paras=("Разработка ведётся по выгрузке конфигурации.",)))
b = _spec(_sec("Общие положения"), _sec("6.2 Источник информации о данных",
                                        paras=("Информация собрана из выгрузки конфигурации.",)),
          name="Y.docx")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    sp = E.intersect_specs([a, b])
out1 = err.getvalue()
run("svarka-pair-found", "[СВЕРКА]" in out1 and "Источник информации" in out1)
run("svarka-has-context",
    "Источник информации" in out1 and "выгрузке конфигурации" in out1)
run("svarka-no-merge",
    E.norm_title("6.1 Источник информации о процессах")
    in (sp.get("variations") or {}).get("excluded_sections", []))

# --- (2) merge по synonyms.json — детерминированно
syn = {"merge": {E.norm_title("6.2 Источник информации о данных"):
                 E.norm_title("6.1 Источник информации о процессах")},
       "insufficient": []}
err = io.StringIO()
with contextlib.redirect_stderr(err):
    sp2a = E.intersect_specs([a, b], synonyms=syn)
out2 = err.getvalue()
run("merge-svarka-empty", "[СВЕРКА]" not in out2)
run("merge-applied",
    any(s["title"] == "6.1 Источник информации о процессах" for s in sp2a.get("sections") or [])
    and E.norm_title("6.2 Источник информации о данных")
                not in (sp2a.get("variations") or {}).get("excluded_sections", []))
# повторный прогон — spec идентичен
err = io.StringIO()
with contextlib.redirect_stderr(err):
    sp2b = E.intersect_specs([a, b], synonyms=syn)
run("merge-deterministic", sp2a == sp2b and "[СВЕРКА]" not in err.getvalue())

# --- (3) insufficient → обе сигнатуры в variations
syn3 = {"merge": {}, "insufficient": [[E.norm_title("6.1 Источник информации о процессах"),
                                       E.norm_title("6.2 Источник информации о данных")]]}
err = io.StringIO()
with contextlib.redirect_stderr(err):
    sp3 = E.intersect_specs([a, b], synonyms=syn3)
ex3 = (sp3.get("variations") or {}).get("excluded_sections") or []
run("insufficient-both-in-variations",
    E.norm_title("6.1 Источник информации о процессах") in ex3
    and E.norm_title("6.2 Источник информации о данных") in ex3)
run("insufficient-question-printed",
    "недостаточно" in err.getvalue().lower())

# --- (4) [РАЗВОДКА]: одинаковый заголовок, разные таблицы
TBL_C = (((["Код", "Наименование"], [["1", "А"]]),))
TBL_D = (((["Склад", "Ячейка", "Приоритет"], [["С1", "Я1", "1"]]),))
c = _spec(_sec("Параметры", level=2, tables=TBL_C))
d = _spec(_sec("Параметры", level=2, tables=TBL_D), name="Y.docx")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    sp4 = E.intersect_specs([c, d])
out4 = err.getvalue()
run("razvodka-printed", "[РАЗВОДКА]" in out4)
run("razvodka-no-silent-merge",
    any(s["title"] == "Параметры" for s in sp4.get("sections") or []))

# --- (5) далёкие сигнатуры — пар нет
e1 = _spec(_sec("Общие положения"), _sec("Порядок работы склада"))
e2 = _spec(_sec("Общие положения"), _sec("Настройка весового контроля"),
           name="Y.docx")
err = io.StringIO()
with contextlib.redirect_stderr(err):
    E.intersect_specs([e1, e2])
run("svarka-no-far-pairs", "[СВЕРКА]" not in err.getvalue())

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
