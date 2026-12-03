# -*- coding: utf-8 -*-
"""Тесты 1.1/1.2: закрытие процессов Unica (handshake/index).

Негатив/позитив:
- handshake без ответа → [FAIL] + terminate/wait вызваны (нет зависших);
- index без ответа → [FAIL] + terminate/wait вызваны;
- BrokenPipeError при write не должен оставлять процесс зависшим;
- Proc-leak при исключении внутри тела — finally всё равно завершает.
"""
import os
import sys
import io
import contextlib
from unittest import mock
from unittest.mock import patch, MagicMock
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


class FakeProc:
    def __init__(self, *a, **k):
        self.stdin = MagicMock()
        self.stdin.write.return_value = None
        self.stdout = io.BytesIO(b"")
        self.stderr = MagicMock()
        self.terminated = False
        self.killed = False
        self.waited = False
        self.wait = MagicMock(side_effect=self._wait)

    def _wait(self, *a, **k):
        self.waited = True
        return 0

    def terminate(self):
        self.terminated = True


    def kill(self):
        self.killed = True

    def close(self):
        pass


# --- handshake: нет ответа → FAIL + закрытие процессов ---
fake = FakeProc()
with patch("subprocess.Popen", lambda *a, **k: fake),      patch.object(preflight, "_unica_bootstrap", lambda *a, **k: __file__):
    with contextlib.redirect_stdout(io.StringIO()):
        lines = preflight._check_unica_handshake("root", "win-x64", timeout=1)
joined = "\n".join(lines)
run("handshake-timeout-fail", any("[FAIL]" in l for l in lines))
run("handshake-proc-killed", fake.terminated and fake.waited)

# --- handshake: исключение внутри тела → finally закрывает ---
fake2 = FakeProc()


def boom(*a, **k):
    raise RuntimeError("boom")


with patch("subprocess.Popen", boom):
    with contextlib.redirect_stdout(io.StringIO()):
        lines = preflight._check_unica_handshake("root", "win-x64", timeout=1)
run("handshake-exception-fail", any("[FAIL]" in l for l in lines))

# --- index: нет ответа → FAIL + закрытие процессов ---
fake3 = FakeProc()
with patch("subprocess.Popen", lambda *a, **k: fake3):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        lines = preflight._check_unica_index("root", "win-x64", "work",
                                             timeout=2, progress_every=1)
joined = "\n".join(lines)
run("index-timeout-fail", any("[FAIL]" in l for l in lines))
run("index-proc-killed", fake3.terminated and fake3.waited)

# --- index: BrokenPipeError при write → FAIL + закрытие процессов ---
fake4 = FakeProc()
fake4.stdin.write.side_effect = BrokenPipeError(32, "pipe")
with patch("subprocess.Popen", lambda *a, **k: fake4):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        lines = preflight._check_unica_index("root", "win-x64", "work",
                                             timeout=2, progress_every=1)
run("index-brokenpipe-fail", any("[FAIL]" in l for l in lines))
run("index-brokenpipe-killed", fake4.terminated and fake4.waited)

# --- handshake: BrokenPipeError при write → FAIL + закрытие процессов ---
fake5 = FakeProc()
fake5.stdin.write.side_effect = BrokenPipeError(32, "pipe")
with patch("subprocess.Popen", lambda *a, **k: fake5),      patch.object(preflight, "_unica_bootstrap", lambda *a, **k: __file__):
    with contextlib.redirect_stdout(io.StringIO()):
        lines = preflight._check_unica_handshake("root", "win-x64", timeout=1)
run("handshake-brokenpipe-fail", any("[FAIL]" in l for l in lines))
run("handshake-brokenpipe-killed", fake5.terminated and fake5.waited)

# --- _run_bootstrap_proc: wait(5) таймаут → kill fallback ---
fake6 = FakeProc()
fake6.wait.side_effect = [Exception("timeout"), None]  # первый wait — таймаут, второй — после kill
with patch("subprocess.Popen", lambda *a, **k: fake6):
    with contextlib.redirect_stdout(io.StringIO()):
        with preflight._run_bootstrap_proc(["x", "run"]):
            pass
run("bootstrap-kill-fallback", fake6.killed and fake6.terminated)

# --- 3.1 Word COM: quit-failure не должен виснуть и не должен OK ---
import types


def _minimal_pdf():
    """Валидный минимальный 1-страничный PDF (читается pymupdf)."""
    import io as _io
    NL = chr(10)
    header = b"%PDF-1.4" + NL.encode()
    stream = b"BT /F1 12 Tf 100 700 Td (preflight) Tj ET"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>",
        b"<< /Length %d >>" % len(stream) + NL.encode() + b"stream" + NL.encode() + stream + NL.encode() + b"endstream",
    ]
    out = _io.BytesIO()
    out.write(header)
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write((str(i) + " 0 obj" + NL).encode() + body + NL.encode() + b"endobj" + NL.encode())
    xref_pos = out.tell()
    n = len(objs) + 1
    out.write(("xref" + NL + "0 " + str(n) + NL).encode())
    out.write(b"0000000000 65535 f " + NL.encode())
    for off in offsets:
        out.write(("%010d 00000 n " % off + NL).encode())
    out.write(("trailer" + NL + "<< /Size " + str(n) + " /Root 1 0 R >>" + NL).encode())
    out.write(("startxref" + NL + str(xref_pos) + NL + "%%EOF").encode())
    return out.getvalue()


def _fake_word_module(quit_raises, render_ok=True, visible_raises=False,
                      open_raises=False, close_raises=False):
    """Полная изоляция: GetActiveObject НЕ регистрируется — код, который
    подключается к пользовательскому экземпляру, упадёт с AttributeError."""
    m = types.ModuleType("win32com")
    c = types.ModuleType("win32com.client")
    registry = {"closes": 0, "quits": 0, "visible_set": 0, "open_calls": 0}

    class FakeDoc:
        def ExportAsFixedFormat(self, pdf, fmt=None):
            if not render_ok:
                raise RuntimeError("export boom")
            with open(pdf, "wb") as f:
                f.write(_minimal_pdf())

        def Close(self, save=None):
            registry["closes"] += 1
            if close_raises:
                raise RuntimeError("close boom")

    class FakeDocuments:
        def Open(self, path):
            registry["open_calls"] += 1
            if open_raises:
                raise RuntimeError("open boom")
            return FakeDoc()

    class FakeWord:
        def __init__(self):
            self.Documents = FakeDocuments()
            registry["visible_set"] = 0

        def Quit(self):
            registry["quits"] += 1
            if quit_raises:
                raise RuntimeError("quit boom")

        @property
        def Visible(self):
            return True

        @Visible.setter
        def Visible(self, value):
            if visible_raises:
                raise RuntimeError("visible boom")
            registry["visible_set"] += 1

    def _new_word(name=None):
        return FakeWord()

    c.DispatchEx = _new_word
    m.client = c
    return m, c, registry


with tempfile.TemporaryDirectory() as td:
    wm, wc, _ = _fake_word_module(True)
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined_wq = " ".join(buf_lines)
    run("word-quit-failure-no-ok", "[OK  ]" not in joined_wq)

    # success case: DispatchEx OK + Quit OK + рендер → OK
    wm2, wc2, _ = _fake_word_module(False, render_ok=True)
    buf2 = []
    _pf._line = lambda *a, **k: buf2.append("[%s] %s" % (a[0], a[1])) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm2, "win32com.client": wc2}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined_ok = " ".join(buf2)
    run("word-ok", "[OK  ] Word COM" in joined_ok)

    # render failure: ExportAsFixedFormat падает → НЕ OK
    wm3, wc3, _ = _fake_word_module(False, render_ok=False)
    buf3 = []
    _pf._line = lambda *a, **k: buf3.append("[%s] %s" % (a[0], a[1])) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm3, "win32com.client": wc3}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined_rf = " ".join(buf3)
    run("word-render-failure-no-ok", "[OK  ]" not in joined_rf)

# --- 3.4 (новая семантика): отдельный экземпляр, GetActiveObject НЕ используется ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(False)
    assert not hasattr(wc, "GetActiveObject"), "fake должен без GetActiveObject"
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined = " ".join(buf_lines)
    run("isolation-ok", "[OK  ] Word COM" in joined)
    run("isolation-quit-once", reg["quits"] == 1)
    run("isolation-visible-set", reg["visible_set"] == 1)
    run("isolation-doc-closed", reg["closes"] == 1)

# --- 3.5: пользовательский Word НЕ используется даже под прицелом ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(False, visible_raises=True)
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined = " ".join(buf_lines)
    run("visible-error-swallowed", "[OK  ] Word COM" in joined)
    run("visible-error-quit-once", reg["quits"] == 1)
    run("visible-error-doc-closed", reg["closes"] == 1)

# --- 3.6: ошибка открытия документа — документ не открыт, Quit всё равно ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(False, open_raises=True)
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined = " ".join(buf_lines)
    run("open-error-no-ok", "[OK  ]" not in joined)
    run("open-error-quit", reg["quits"] == 1)
    run("open-error-doc-not-closed", reg["closes"] == 0)

# --- 3.7: ошибка рендера — документ закрывается, Quit вызывается, честный FAIL ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(False, render_ok=False)
    import preflight as _pf
    orig_line = _pf._line
    _pf._line = lambda *a, **k: "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    run("render-error-doc-closed", reg["closes"] == 1)
    run("render-error-quit", reg["quits"] == 1)

# --- 3.8: ошибка Close НЕ маскирует исходную ошибку рендера ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(False, render_ok=False, close_raises=True)
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined = " ".join(buf_lines)
    run("close-error-render-msg-preserved", "не запустился/не рендерит" in joined)
    run("close-error-no-ok", "[OK  ]" not in joined)

# --- 3.9: ошибка Quit диагностируется, рендер прошёл ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(True)
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined = " ".join(buf_lines)
    run("quit-error-no-ok", "[OK  ]" not in joined)
    run("quit-error-msg", "не закрылся" in joined)

# --- 3.10: ошибка рендера + успех Quit — всё равно честный FAIL ---
with tempfile.TemporaryDirectory() as td:
    wm, wc, reg = _fake_word_module(False, render_ok=False)
    import preflight as _pf
    buf_lines = []
    orig_line = _pf._line
    _pf._line = lambda *a, **k: buf_lines.append("[%s] %s %s" % (a[0], a[1], a[2] if len(a) > 2 else "")) or "x"
    try:
        with mock.patch.dict(sys.modules, {"win32com": wm, "win32com.client": wc}):
            _pf.check_word_com(td)
    finally:
        _pf._line = orig_line
    joined = " ".join(buf_lines)
    run("render-fail-no-ok", "[OK  ]" not in joined)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
