# -*- coding: utf-8 -*-
"""Тест изоляции Word COM рендера (PF-11): crash подлока — не silent crash.

Негатив (до фикса): access violation внутри win32com убивал процесс наглухо
(rc=3221225477, пустой stdout/stderr) — verify_template.py не достигал отчёта.
Позитив: Word рендер вынесен в subprocess; падение ребёнка (rc!=0) → fallback
к LibreOffice (или честный FAIL в отчёте), процесс переживает, stdout не пустой.

Сетевая/Word-композитность не зависит от наличия Word: код ASCII-only компилируется,
а render_png на этом окружении обязан вернуть список PNG (пустой) и честный FAIL-лайн.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
sys.path.insert(0, SC)

import verify_template  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# 1. код subprocess-рендера компилируется (ASCII-only, корректный синтаксис)
code = verify_template._WORD_COM_RENDER_CODE
try:
    compile(code, "<word-com>", "exec")
    run("word-render-code-compiles", True)
except SyntaxError as e:
    run("word-render-code-compiles", False)
    print("  SyntaxError:", e)


# 2. тест обёртки: subprocess.run с невалидными путями → RuntimeError, не crash
work = tempfile.mkdtemp(prefix="render-isolate-")
docx = os.path.join(work, "tpl.docx")
# мини-DOCX (пустой zip-ish) — не читается Word, но subprocess-путь отработает
open(docx, "wb").write(b"PK\x05\x06" + b"\x00" * 18)
pdf = os.path.join(work, "out.pdf")
try:
    verify_template.render_to_pdf(docx, pdf)
    run("broken-render-raises-not-crashes", False)
except RuntimeError as e:
    run("broken-render-raises-not-crashes", "Word COM" in str(e) or "LibreOffice" in str(e))
    print("  ->", str(e)[:200])

# 3. render_png на этом окружении: честный FAIL-лайн, список PNG пуст, не crash
try:
    from verify_template import Report, render_png
    rep = Report()
    pngs = render_png(docx, work, rep)
    outs = " ".join(f"{n} {d}" for n, _, d in rep.checks)
    run("render-png-honest-fail",
        pngs == [] and "Рендер PNG" in outs and "render_to_pdf" in outs)
except Exception as e:
    run("render-png-honest-fail", False)
    print("  Unexpected:", e)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
