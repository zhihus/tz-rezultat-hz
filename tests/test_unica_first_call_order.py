# -*- coding: utf-8 -*-
"""Регрессия порядка: первый живой вызов Unica — ДО аналитических действий.

Закрепляет (unica-first-call-order, W07/W08):
- в SKILL.md пункт INDEXING (первый вызов `unica.search`) стоит ПЕРЕД
  «DESCRIPTION GATE» (check_description.py) и закреплён после успешного
  финального Phase B;
- в step-protocol.ru.md первый вопрос пользователю разрешён только после
  живого warm-up и до DESCRIPTION GATE;
- исключение DESCRIPTION GATE закреплено (exit 42 → стоп + verbatim).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


MARK = "INDEXING"
GATE = "DESCRIPTION GATE"

# Текущий контракт (W07/W08): первая индексирующая вызов `unica.search` —
# ПОСЛЕ успешного финального Phase B и ДО любого первого вопроса пользователю
# и DESCRIPTION GATE. Запрещённые до первого живого вызова действия закреплены в
# INDEXING-пункте (SKILL.md) и INITIAL DESCRIPTION PACK-строке (step-protocol).
FORBIDDEN = ["check_description.py"]


def check_doc(label, path):
    txt = open(path, encoding="utf-8").read()
    flat = " ".join(txt.split())
    low = flat.lower()
    g = flat.find(GATE)
    run(f"{label}: gate present", g >= 0)
    run(f"{label}: check_description.py mentioned", "check_description.py" in flat)
    run(f"{label}: exit 42 gate exception", "exit 42" in low)
    run(f"{label}: no user question before first live unica.search",
        "first live unica.search" in low or "first live unica call" in low)
    if label == "SKILL.md":
        m = flat.find(MARK)
        run(f"{label}: marker present", m >= 0)
        run(f"{label}: marker index BEFORE gate", 0 <= m < g)
    else:
        run(f"{label}: first user question only after live warm-up",
            "first user question" in low and "warm-up" in low)


check_doc("SKILL.md", os.path.join(S, "SKILL.md"))
check_doc("step-protocol", os.path.join(S, "references", "step-protocol.ru.md"))

# --- W10: выбор control BSL symbol и точный control search ---
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import preflight  # noqa: E402

run("w10-control-symbol-procedure",
    preflight._unica_control_symbol_from_text(
        "Процедура ОбработатьДокумент(Документ) ЭкспортДанных()") == "ОбработатьДокумент")
run("w10-control-symbol-function",
    preflight._unica_control_symbol_from_text("Функция Вычислить(x) КонецФункции") == "Вычислить")
run("w10-control-symbol-method",
    preflight._unica_control_symbol_from_text("Метод Проверить()") == "Проверить")
run("w10-control-symbol-none-without-signature",
    preflight._unica_control_symbol_from_text("просто текст без сигнатур") is None)
run("w10-control-symbol-none-on-non-string",
    preflight._unica_control_symbol_from_text(None) is None)
run("w10-control-search-params-exact",
    preflight._unica_control_search_params("ОбработатьДокумент")
    == {"query": "ОбработатьДокумент", "corpus": "text", "role": "symbol"})
run("w10-control-search-params-strips-and-rejects-empty",
    preflight._unica_control_search_params("  Обработать  ")["query"] == "Обработать"
    and preflight._unica_control_search_params("") is None
    and preflight._unica_control_search_params("   ") is None
    and preflight._unica_control_search_params(None) is None)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)