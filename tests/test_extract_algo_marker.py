# -*- coding: utf-8 -*-
"""Тест extract_spec: маркер раздела алгоритмов не тонет в исключениях
(урок V9, живой прогон 2026-11-19, прескипция №3 архитектору).

Негатив (до фикса): «Описание работы алгоритмов АРМ…» (раздел-маркер
места алгоритмов в -10) попадает в excluded_sections как обычная
вариация — ключевой сигнал «алгоритмы идут после объектов» отфильтрован.
Позитив: маркерные разделы выносятся в variations.marker_sections с
пометкой, а не смешиваются с рядовыми исключениями.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import extract_spec  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


excluded = [
    "Описание работы алгоритмов АРМ или заполнения данных объектов",
    "Описание отчетов, формируемых на основе данных регистрации",
    "Схема функциональной модели",
]
markers, rest = extract_spec._split_marker_variations(excluded)

run("algo-section-is-marker",
    any("алгоритм" in m.lower() for m in markers))
run("ordinary-not-marker",
    all("алгоритм" not in r.lower() for r in rest))
run("all-excluded-accounted",
    sorted(markers + rest) == sorted(excluded))
run("empty-safe", extract_spec._split_marker_variations([]) == ([], []))
# форма слова не важна: алгоритмы/алгоритмах/Алгоритмы — маркер
markers2, rest2 = extract_spec._split_marker_variations(
    ["Алгоритмы работы с объектом", "Описание отчетов"])
run("any-word-form-is-marker",
    len(markers2) == 1 and "Алгоритмы" in markers2[0] and len(rest2) == 1)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
