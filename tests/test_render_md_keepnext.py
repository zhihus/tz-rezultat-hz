# -*- coding: utf-8 -*-
"""Тест render_md: блок «заглушка скриншота + подпись рисунка» держится
вместе (урок V9, живой прогон 2026-11-19 — визуальный судья поймал
разрыв: заглушка внизу стр. 1, подпись «Рисунок - 1» вверху стр. 2).

Негатив (до фикса): keep_with_next не ставится — пара разрывается.
Позитив: у заглушки keep_with_next=True (прилипает к подписи).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import render_md  # noqa: E402
from docx import Document  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


doc = Document()
render_md.render(doc, [("p", "Настройка отображения (Рисунок - 1).")],
                 font=None)
texts = [p.text for p in doc.paragraphs]
ph = next(p for p in doc.paragraphs
          if p.text.startswith("[СКРИНШОТ"))
cap = next(p for p in doc.paragraphs
           if p.text.startswith("Рисунок - 1"))
run("placeholder-keepnext",
    bool(ph.paragraph_format.keep_with_next))
run("caption-plain",
    not cap.paragraph_format.keep_with_next)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
