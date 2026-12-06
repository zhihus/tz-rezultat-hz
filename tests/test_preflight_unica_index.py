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

# --- W09: бэкофф вариант C + native task wait ---
_WM = preflight._unica_wait_delay_ms
_WD = preflight._unica_wait_decision
_W = preflight._unica_wait_native_wait_ms

run("w09-task-id-preserved-structured",
    preflight._unica_task_id_from({"result": {"structuredContent": {"status": "working", "taskId": "11111111-2222-4333-8444-555555555555"}}})
    == "11111111-2222-4333-8444-555555555555")
run("w09-task-id-preserved-nested",
    preflight._unica_task_id_from({"result": {"content": [{"type": "text", "text": "working: task 22222222-3333-4444-8555-666666666666"}], "structuredContent": {"taskId": "22222222-3333-4444-8555-666666666666"}}})
    == "22222222-3333-4444-8555-666666666666")
run("w09-task-id-missing-is-none",
    preflight._unica_task_id_from({"result": {"content": [{"type": "text", "text": "ok"}]}}) is None)

run("w09-retry-after-honored",
    _WM({"result": {"structuredContent": {"retryAfterMs": 5000}}}, 0) == 5000)
run("w09-retry-after-clamped-below",
    _WM({"retryAfterMs": 50}, 0) == 1000)
run("w09-retry-after-clamped-above",
    _WM({"retryAfterMs": 99999}, 0) == 30000)
run("w09-fallback-delays-by-index",
    _WM({}, 0) == 2000 and _WM({}, 1) == 4000 and _WM({}, 2) == 8000
    and _WM({}, 3) == 16000 and _WM({}, 4) == 30000 and _WM({}, 9) == 30000)

run("w09-wait-ms-bounded",
    _W({"retryAfterMs": 30000}, 0) == 7000
    and _W({"retryAfterMs": 100}, 0) == 1000
    and _W({}, 2) == 7000 and _W({}, 4) == 7000)

run("w09-decision-wait-when-pending",
    _WD(0, 0, {"taskId": "x", "status": "working"})["action"] == "wait")
run("w09-decision-stop-max-polls",
    _WD(20, 1000, {"taskId": "x"})["reason"] == "max_polls_reached")
run("w09-decision-stop-max-total",
    _WD(1, 300000, {"taskId": "x"})["reason"] == "max_total_wait_reached")
run("w09-decision-cancellation",
    _WD(0, 0, {"taskId": "x"}, cancelled=True)["reason"] == "cancellation")
run("w09-decision-provider-absent",
    _WD(0, 0, {"status": "provider_absent"})["reason"] == "provider_absent"
    and _WD(0, 0, {"result": {"content": [{"text": "provider_absent: index not available"}]}})["reason"] == "provider_absent")
run("w09-decision-result-present-stops",
    _WD(0, 0, {"status": "done"})["reason"] == "result_present"
    and _WD(0, 0, {"ok": True})["reason"] == "result_present")
run("w09-decision-not-pending-stops",
    _WD(0, 0, {"result": {"content": [{"text": "неожиданный ответ"}]}})["reason"] == "not_pending")
run("w09-decision-task-id-preserved",
    _WD(0, 0, {"taskId": "keep-me", "status": "working"})["task_id"] == "keep-me")

# --- W09 review regressions ---
run("w09-ok-wrapper-with-working-task-remains-pending",
    _WD(0, 0, {"ok": True, "data": {"status": "working", "taskId": "task-1"}})["action"] == "wait")
run("w09-ok-wrapper-alone-is-not-task-completion",
    _WD(0, 0, {"ok": True})["reason"] == "not_pending")
run("w09-expected-task-id-survives-poll-response-without-id",
    _WD(1, 1000, {"status": "working"}, expected_task_id="original")["task_id"] == "original")
run("w09-task-id-mismatch-fails-closed",
    _WD(1, 1000, {"status": "working", "taskId": "other"},
        expected_task_id="original")["reason"] == "task_id_mismatch")
run("w09-terminal-result-on-last-poll-wins-over-limit",
    _WD(20, 300000, {"status": "completed", "result": {"hits": [1]}})["reason"] == "result_present")
run("w09-working-without-task-id-does-not-poll",
    _WD(0, 0, {"status": "working"})["reason"] == "missing_task_id")
run("w09-dependency-pending-without-task-id-retries-search",
    _WD(0, 0, {"status": "dependencyPending"})["mode"] == "search_retry")

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
