# -*- coding: utf-8 -*-
"""Тест render_md: отступы иерархии заголовков (урок 2026-11-19).

Негатив (до фикса): все заголовки прижаты к левому краю — подчинённые
разделы визуально не смещены относительно головного.
Позитив: левый отступ растёт с уровнем (H1 без отступа, каждый уровень
глубже — на шаг вправо).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts"))
import render_md  # noqa: E402
from docx import Document  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


doc = Document()
render_md.render(doc, [("h", 1, "Раздел"), ("h", 2, "Подраздел"),
                       ("h", 3, "Пункт")], font=None)
by_style = {p.style.name: p for p in doc.paragraphs
            if (p.style.name or "").startswith("Heading")}


def ind(style):
    p = by_style.get(style)
    if p is None or p.paragraph_format.left_indent is None:
        return 0
    return int(p.paragraph_format.left_indent.twips)


run("h1-no-indent", ind("Heading 1") == 0)
run("h2-indented", ind("Heading 2") > ind("Heading 1"))
run("h3-indented-more", ind("Heading 3") > ind("Heading 2"))
# умеренный сдвиг: «немножко вправо», не половина страницы
run("h2-modest", 200 <= ind("Heading 2") <= 800)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
