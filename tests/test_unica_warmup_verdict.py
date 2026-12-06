# -*- coding: utf-8 -*-
"""unica-live-session-warmup §4: однозначное условие готовности индекса.

`_unica_index_verdict` переиспользуется как вердикт живого вызова.
Готовность — только по валидному результату: не `working`, нет
`error`/`isError`, нет `invalid_state`, не пустой. Асинхронный ответ
`working` (taskId) — НЕ готовность (статус WORKING → опрос
`unica_task_result`).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


V = preflight._unica_index_verdict

# --- негатив: не готов ---
# 1. асинхронный «working» (structuredContent: status + taskId) → WORKING
working_sc = {"result": {"content": [],
                         "structuredContent": {"status": "working",
                                               "taskId": "11111111-2222-4333-8444-555555555555"}}}
st, why = V(working_sc)
run("working-structured-not-ready", st == "WORKING" and "taskId" in why)

# 2. асинхронный «working» (текст начинается с «working») → WORKING
working_txt = {"result": {"content": [
    {"type": "text",
     "text": "working: task 11111111-2222-4333-8444-555555555555 in progress"}]}}
st, why = V(working_txt)
run("working-text-not-ready", st == "WORKING")

# 3. RPC error → не готов
st, why = V({"error": {"code": -32602, "message": "bad"}})
run("rpc-error-not-ready", st == "FAIL")

# 4. isError → не готов
st, why = V({"result": {"isError": True,
                        "content": [{"type": "text", "text": "boom"}]}})
run("iserror-not-ready", st == "FAIL")

# 5. invalid_state → не готов
st, why = V({"result": {"content": [
    {"type": "text", "text": "invalid_state: v8project.yaml is present but invalid"}]}})
run("invalid-state-not-ready", st == "FAIL")

# 6. пустой → не готов
st, why = V({"result": {"content": []}})
run("empty-not-ready", st != "OK")

# --- позитив: готов ---
# 7. валидный результат → готов
st, why = V({"result": {"content": [
    {"type": "text", "text": "hits: Конфигурация"}]}})
run("valid-ready", st == "OK")

# 8. structuredContent с результатом → готов
st, why = V({"result": {"content": [],
                        "structuredContent": {"status": "done", "hits": 3}}})
run("structured-done-ready", st == "OK")

# 9. async → task_result вернул валидный результат → готов
st, why = V({"result": {"content": [
    {"type": "text", "text": "task result: Конфигурация найдена"}]}})
run("task-result-ready", st == "OK")

# --- W09: бэкофф вариант C (retryAfterMs-first) ---
_WM2 = preflight._unica_wait_delay_ms
run("w09-warmup-retry-after-honored",
    _WM2({"taskId": "t", "retryAfterMs": 7000}, 0) == 7000)
run("w09-warmup-fallback-cap-30s",
    _WM2({}, 10) == 30000 and _WM2({}, 2) == 8000)
run("w09-warmup-task-id-from-working",
    preflight._unica_task_id_from({"result": {"structuredContent": {"status": "working", "taskId": "11111111-2222-4333-8444-555555555555"}}})
    == "11111111-2222-4333-8444-555555555555")

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)