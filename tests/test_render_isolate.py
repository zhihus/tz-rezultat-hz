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

# 4. hang-процесс: ребёнок зависает → timeout ловит, вызывающий не висит
import time
import types

_orig_sub = verify_template.subprocess


class _SlowRunner:
    def run(self, *a, **k):
        raise subprocess.TimeoutExpired(cmd="fake", timeout=1)


verify_template.subprocess = types.SimpleNamespace(run=_SlowRunner().run,
                                                  TimeoutExpired=subprocess.TimeoutExpired,
                                                  SubprocessError=subprocess.SubprocessError)
try:
    started = time.monotonic()
    try:
        verify_template.render_to_pdf(docx, os.path.join(work, "hang.pdf"))
        run("hang-render-raises-not-hangs", False)
    except RuntimeError as e:
        elapsed = time.monotonic() - started
        run("hang-render-raises-not-hangs", elapsed < 10
            and ("Word COM" in str(e) or "LibreOffice" in str(e)))
        print("  ->", str(e)[:200], f"({elapsed:.1f}s)")
finally:
    verify_template.subprocess = _orig_sub

# 5. осиротевший PDF убирается после каждого неудачного рендера


class _FailThatLeavesPdf:
    def run(self, cmd, *a, **k):
        pdf_abs = str(cmd[-1])
        with open(pdf_abs, "wb") as f:
            f.write(b"partial-orphan")
        return types.SimpleNamespace(returncode=1, stderr=b"boom")


verify_template.subprocess = types.SimpleNamespace(run=_FailThatLeavesPdf().run,
                                                  TimeoutExpired=subprocess.TimeoutExpired,
                                                  SubprocessError=subprocess.SubprocessError)
try:
    orphan_pdf = os.path.join(work, "orphan.pdf")
    try:
        verify_template.render_to_pdf(docx, orphan_pdf)
        run("orphan-pdf-cleaned-up", False)
    except RuntimeError as e:
        run("orphan-pdf-cleaned-up", not os.path.exists(orphan_pdf))
        print("  ->", str(e)[:200])
finally:
    verify_template.subprocess = _orig_sub

# 6. обе рендереры провалились → в сообщении есть причины обоих (Word + LibreOffice)


class _WordFails:
    def run(self, cmd, *a, **k):
        # Word-путь: ребёнок завершился ненулевым кодом со своей диагностикой
        return types.SimpleNamespace(returncode=1, stderr=b"word-crash: access violation")


verify_template.subprocess = types.SimpleNamespace(run=_WordFails().run,
                                                  TimeoutExpired=subprocess.TimeoutExpired,
                                                  SubprocessError=subprocess.SubprocessError)
try:
    try:
        verify_template.render_to_pdf(docx, os.path.join(work, "both-fail.pdf"))
        run("both-renderers-fail-reports-both", False)
    except RuntimeError as e:
        msg = str(e)
        run("both-renderers-fail-reports-both",
            "Word COM" in msg and "rc=1" in msg
            and "access violation" in msg
            and "LibreOffice" in msg)
finally:
    verify_template.subprocess = _orig_sub


# 7. два независимых рендера конкурентно не конфликтуют на временных файлах
import threading

work7 = tempfile.mkdtemp(prefix="render-concurrent-")
docx7a = os.path.join(work7, "a.docx")
docx7b = os.path.join(work7, "b.docx")
with open(docx7a, "wb") as f: f.write(b"PK\x05\x06" + b"\x00" * 18)
with open(docx7b, "wb") as f: f.write(b"PK\x05\x06" + b"\x00" * 18)
pdf7a = os.path.join(work7, "a.pdf")
pdf7b = os.path.join(work7, "b.pdf")


class _OkRender:
    def run(self, cmd, *a, **k):
        pdf_abs = str(cmd[-1])
        with open(pdf_abs, "wb") as f:
            f.write(b"pdf-bytes")
        return types.SimpleNamespace(returncode=0, stderr=b"")


verify_template.subprocess = types.SimpleNamespace(
    run=_OkRender().run,
    TimeoutExpired=subprocess.TimeoutExpired,
    SubprocessError=subprocess.SubprocessError)

state7 = {"a": None, "b": None}


def _render_one(which, docx, pdf):
    try:
        state7[which] = verify_template.render_to_pdf(docx, pdf)
    except RuntimeError as e:
        state7[which] = "ERR: %s" % str(e)[:120]


t1 = threading.Thread(target=_render_one, args=("a", docx7a, pdf7a))
t2 = threading.Thread(target=_render_one, args=("b", docx7b, pdf7b))
t1.start(); t2.start(); t1.join(); t2.join()
verify_template.subprocess = _orig_sub
run("concurrent-renders-no-conflict",
    state7["a"] == "word-com" and state7["b"] == "word-com"
    and os.path.getsize(pdf7a) > 0 and os.path.getsize(pdf7b) > 0)
print("  ->", state7)

# 8. таймаут реального ребёнка (sleep): процесс убит не позднее timeout,
#    оркестр PDF не осиротел (clean-up после каждой попытки)
_orig_code = verify_template._WORD_COM_RENDER_CODE
verify_template._WORD_COM_RENDER_CODE = "import time; time.sleep(60)"
orphan_pdf = os.path.join(work7, "orphan-real.pdf")
docx_r = os.path.join(work7, "real.docx")
with open(docx_r, "wb") as f:
    f.write(b"PK\x05\x06" + b"\x00" * 18)
started8 = time.monotonic()
try:
    try:
        verify_template.render_to_pdf(docx_r, orphan_pdf, timeout=1)
        run("real-timeout-no-orphan-pdf", False)
    except RuntimeError as e:
        elapsed = time.monotonic() - started8
        # 3 попытки по timeout=1 + kill → elapsed заметно меньше 60s
        run("real-timeout-no-orphan-pdf",
            elapsed < 30
            and not os.path.exists(orphan_pdf))
        print("  ->", str(e)[:180], f"({elapsed:.1f}s)")
finally:
    verify_template._WORD_COM_RENDER_CODE = _orig_code

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
