# -*- coding: utf-8 -*-
"""unica-live-session-warmup §3: preflight не прогревает индекс и не
заявляет его готовность.

При живом v8project.yaml preflight:
- НЕ запускает `_check_unica_index` (bootstrap-процесс для прогрева);
- НЕ печатает `[OK] Unica index` (готовность не заявлена);
- печатает информационную строку «прогрев — первым живым вызовом в
  сессии (агент)»;
- проверяет живую сессию (`_check_unica_session` вызван).
Handshake-проба сохраняется (доказывает работоспособность бинарника кэша,
не сессию и не индекс).
"""
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


tmp = tempfile.mkdtemp(prefix="unica-nofalse-")
plugin_base = os.path.join(tmp, "cache")
plugin_root = os.path.join(plugin_base, "9.9.9")
os.makedirs(plugin_root, exist_ok=True)
open(os.path.join(plugin_root, ".mcp.json"), "w").write("{}")
with open(os.path.join(plugin_root, "runtime-manifest.json"),
          "w", encoding="utf-8") as f:
    json.dump({"pluginVersion": "9.9.9", "artifacts": {}}, f)
target = preflight._unica_target()
boot_dir = os.path.join(plugin_root, "bootstrap", "bin", target)
os.makedirs(boot_dir, exist_ok=True)
boot_exe = "unica-bootstrap.exe" if target == "win-x64" else "unica-bootstrap"
open(os.path.join(boot_dir, boot_exe), "wb").write(b"fake-bootstrap")

work = tempfile.mkdtemp(prefix="unica-nofalse-work-")
open(os.path.join(work, "v8project.yaml"), "w", encoding="utf-8").write(
    "source-set:\n- name: main\n  path: cf\n")

idx_calls = []
sess_calls = []


def _idx(*a, **k):
    idx_calls.append(a)
    return []


def _sess(*a, **k):
    sess_calls.append(a)
    return ["[OK  ] Unica session: mocked"]


buf = io.StringIO()
with mock.patch.object(preflight, "_check_unica_index", _idx), \
     mock.patch.object(preflight, "_check_unica_session", _sess):
    with redirect_stdout(buf):
        preflight._unica_plugin_block(work, plugin_base=plugin_base,
                                      do_handshake=False)
out = buf.getvalue()
run("no-index-warmup-called", not idx_calls)
run("no-unica-index-line", "Unica index" not in out)
run("info-warmup-line",
    "прогрев" in out and "первым живым вызовом" in out)
run("session-check-wired", bool(sess_calls))

# --- W10: failed/NotRun несмотря на ok:true + rejection paths ---
GREEN = {"ok": True, "data": {"status": "ok", "ready": True,
                              "repositoryReady": True,
                              "readinessState": "complete", "checks": [],
                              "diagnosticCount": 0, "diagnostics": []},
         "page": {"stoppedBy": "complete"}}
FAILED_OK = {"ok": True, "summary": "workspace readiness reported findings",
             "data": {"status": "failed", "ready": False,
                      "repositoryReady": False,
                      "readinessState": "complete", "checks": [],
                      "diagnosticCount": 1,
                      "diagnostics": [{"code": "source_roots_missing",
                                       "message": "No v8project.yaml ..."}]},
             "page": {"stoppedBy": "complete"}}
NOT_RUN = {"ok": True, "data": {"status": "not_run", "ready": True,
                                "repositoryReady": True,
                                "readinessState": "complete", "checks": [],
                                "diagnostics": []},
           "page": {"stoppedBy": "complete"}}

run("w10-failed-with-ok-true-verdict-not-ok",
    preflight._unica_check_page_verdict_ok(FAILED_OK) is False)
run("w10-failed-with-ok-true-not-stage11",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]}, [FAILED_OK], True) is False)
run("w10-not-run-not-stage11",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]}, [NOT_RUN], True) is False)
run("w10-control-search-ok-false-not-stage11",
    preflight._unica_readiness_stage11_ok({"ok": False, "hits": [{"x": 1}]}, [GREEN], True) is False)
run("w10-control-search-empty-not-stage11",
    preflight._unica_readiness_stage11_ok({"ok": True, "hits": []}, [GREEN], True) is False)
run("w10-control-search-empty-rejected",
    preflight._unica_control_search_valid({"ok": True, "hits": []}) is False)
run("w10-control-search-valid-hits",
    preflight._unica_control_search_valid({"ok": True, "hits": [{"x": 1}]}) is True)
run("w10-stage11-full-evidence-ok",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]}, [GREEN], True) is True)
run("w10-stage11-metadata-failure-not-ready",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]}, [GREEN], False) is False)
run("w10-stage11-no-premature-readiness-empty-pages",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]}, [], True) is False)
run("w10-stage11-no-premature-readiness-non-dict-page",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]}, ["not-a-dict"], True) is False)

# --- W10 review regressions ---
run("w10-no-stopped-by-complete-is-incomplete",
    preflight._unica_check_page_complete({
        "ok": True,
        "data": {"status": "ok", "ready": True, "repositoryReady": True,
                 "readinessState": "complete", "checks": [], "diagnostics": []}
    }) is False)
run("w10-content-array-without-hit-evidence-is-not-control-search",
    preflight._unica_control_search_valid({
        "ok": True, "result": {"content": [{"type": "text", "text": "No matches"}]}
    }) is False)
run("w10-hits-with-error-are-not-control-search-success",
    preflight._unica_control_search_valid({
        "ok": True, "hits": [{"id": 1}], "error": {"message": "failed"}
    }) is False)
run("w10-diagnostics-entry-without-code-still-blocks",
    preflight._unica_readiness_stage11_ok(
        {"hits": [{"id": 1}]},
        [{"ok": True, "data": {"status": "ok", "ready": True,
                               "repositoryReady": True, "readinessState": "complete",
                               "checks": [], "diagnostics": [{"message": "warning"}]},
          "page": {"stoppedBy": "complete"}}],
        True) is False)
run("w10-checks-may-contain-explicitly-green-items",
    preflight._unica_readiness_stage11_ok(
        {"hits": [{"id": 1}]},
        [{"ok": True, "data": {"status": "ok", "ready": True,
                               "repositoryReady": True, "readinessState": "complete",
                               "checks": [{"name": "workspace", "status": "ok"}],
                               "diagnosticCount": 0, "diagnostics": []},
          "page": {"stoppedBy": "complete"}}],
        True) is True)
run("w10-failed-check-item-blocks",
    preflight._unica_readiness_stage11_ok(
        {"hits": [{"id": 1}]},
        [{"ok": True, "data": {"status": "ok", "ready": True,
                               "repositoryReady": True, "readinessState": "complete",
                               "checks": [{"name": "workspace", "status": "failed"}],
                               "diagnosticCount": 0, "diagnostics": []},
          "page": {"stoppedBy": "complete"}}],
        True) is False)
run("w10-multipage-intermediate-cursor-final-complete",
    preflight._unica_check_pages_complete([
        {"ok": True, "data": {"status": "ok", "ready": True,
                              "repositoryReady": True, "readinessState": "complete",
                              "checks": [], "diagnostics": []},
         "page": {"stoppedBy": "cursor"}, "nextCursor": "cursor-2"},
        {"ok": True, "data": {"status": "ok", "ready": True,
                              "repositoryReady": True, "readinessState": "complete",
                              "checks": [], "diagnostics": []},
         "page": {"stoppedBy": "complete"}}
    ]) is True)
run("w10-multipage-cycle-blocks",
    preflight._unica_check_pages_complete([
        {"ok": True, "data": {"status": "ok", "ready": True,
                              "repositoryReady": True, "readinessState": "complete",
                              "checks": [], "diagnostics": []},
         "page": {"stoppedBy": "cursor"}, "nextCursor": "same"},
        {"ok": True, "data": {"status": "ok", "ready": True,
                              "repositoryReady": True, "readinessState": "complete",
                              "checks": [], "diagnostics": []},
         "page": {"stoppedBy": "complete"}, "nextCursor": "same"}
    ]) is False)
run("w10-unrecognized-page-shape-fails-closed-without-recursion",
    preflight._unica_check_page_evidence({"ok": True, "ready": True}) == {})
run("w10-english-bsl-procedure-signature",
    preflight._unica_control_symbol_from_text("Procedure BuildDocument()") == "BuildDocument")

run("w10-final-complete-with-next-cursor-is-inconsistent",
    preflight._unica_check_pages_complete([
        {"ok": True, "data": {"status": "ok", "ready": True,
                              "repositoryReady": True, "readinessState": "complete",
                              "checks": [], "diagnostics": []},
         "page": {"stoppedBy": "complete"}, "nextCursor": "unexpected"}
    ]) is False)
run("w10-empty-hit-item-is-not-control-search",
    preflight._unica_control_search_valid({"hits": [{}]}) is False)
run("w10-indexing-status-is-not-control-search-ready",
    preflight._unica_control_search_valid({"status": "indexing", "hits": [{"id": 1}]}) is False)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)