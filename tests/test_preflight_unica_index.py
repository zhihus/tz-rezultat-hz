# -*- coding: utf-8 -*-
"""Тест блокирующего прогрева индекса Unica в preflight.

Негатив (до фикса): таймаут 120 с + WARN + штатный фолбэк; один проход
ожидания без прогресса.
Позитив: таймаут → [FAIL]; вердикты OK/FAIL; прогресс печатается.
"""
import os
import sys
import io
import contextlib
from unittest.mock import patch, MagicMock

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


# --- verdicts ---
run("verdict-ok", preflight._unica_index_verdict(
    {"result": {"content": [{"text": "готово"}]}})[0] == "OK")
run("verdict-rpc-error-fail", preflight._unica_index_verdict(
    {"error": {"code": -32601, "message": "nope"}})[0] == "FAIL")
run("verdict-invalid-state-fail", preflight._unica_index_verdict(
    {"result": {"content": [{"text": "invalid_state: config broken"}]}})[0] == "FAIL")


class FakeProc:
    def __init__(self, *a, **k):
        self.stdin = MagicMock()
        self.stdout = iter([])
        self.stderr = MagicMock()

    def terminate(self):
        pass

    def wait(self, *a):
        pass

    def close(self):
        pass


with patch("subprocess.Popen", lambda *a, **k: FakeProc()):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        lines = preflight._check_unica_index("root", "win-x64", "work",
                                            timeout=2, progress_every=1)
    text = buf.getvalue()
    joined = "\n".join(lines)
    run("timeout-is-fail", any("[FAIL]" in l for l in lines))
    run("timeout-not-warn", "[WARN]" not in joined)
    run("progress-printed", "формируется" in text)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
