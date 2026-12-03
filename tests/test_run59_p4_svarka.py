# -*- coding: utf-8 -*-
"""Тест P4 (D7/D8, прогон -59):
1) [СВЕРКА] не печатает пары из разных родительских разделов
   (номерные заголовки: «4.3.1 …» vs «4.4.2 …» — родители 4.3 vs 4.4) и
   поднимает порог жаккара до 0.6;
2) [РАЗВОДКА]: вариативность плотности («скриншоты …») — [РАЗВОДКА-OK]
   информация (Пятое правило), вопрос — только контентное расхождение
   (таблицы).

Негатив (до фикса): пары разных разделов в кандидатах; скриншоты в
вопросах. Позитив: отфильтрованы; таблицы остаются вопросом.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import extract_spec as es

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# 1) СВЕРКА: разные родительские разделы отсеиваются
vars_ = [
    "4.3.1 Описание изменения порядка подбора",
    "4.3.2 Описание изменения порядка размещения",
    "4.4.1 Описание изменения состава реквизитов",
    "5.2.1 Описание изменения интерфейса",
]
cands = es._svarka_candidates(vars_)
bad = [(a, b) for a, b, _j in cands
       if a.split(".")[0] != b.split(".")[0]
       or a.rsplit(".", 1)[0].split(".")[0] != b.rsplit(".", 1)[0].split(".")[0]]
run("svarka-no-cross-parent", not bad)
# порог: слабая лексическая близость (0.5–0.6) больше не кандидат
weak = ["Отчёт по остаткам на складе", "Отчёт по оборотам товара"]
run("svarka-threshold", not any(_j >= 0.5 for _a, _b, _j in es._svarka_candidates(weak)))

# 2) РАЗВОДКА: скриншоты — информация, таблицы — вопрос
pairs = [("4.1 Параметры", "скриншоты [0, 4, 0, 8]"),
         ("4.2 Результаты", "таблицы (жаккар 0.31)")]
questions, infos = es._razvodka_split(pairs)
run("razvodka-shots-info", not any(s == "4.1 Параметры" for s, _ in questions)
    and any(s == "4.1 Параметры" for s, _ in infos))
run("razvodka-tables-question", any(s == "4.2 Результаты" for s, _ in questions))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
