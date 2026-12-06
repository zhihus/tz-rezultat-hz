# -*- coding: utf-8 -*-
"""unica-live-session-warmup §2: preflight проверяет живую MCP-сессию.

`_check_unica_session(work)` читает лог клиента
`~/.zcode/cli/log/zcode-<дата>.jsonl` и сверяет события unica:
- connected с sessionId == активной сессии (env ZCODE_SESSION_ID) и
  workspaceKey == рабочей папке, без failed/closed после → [OK];
- connected в другой сессии / failed-closed после / событий нет → [FAIL];
- нет evidence активной сессии ZCode → [INCOMPLETE] + блокер (только ZCode).
"""
import json
import os
import sys
import tempfile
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


ACTIVE = "sess_active-0000-0000-0000-000000000000"
OTHER = "sess_other-0000-0000-0000-000000000000"
WORK = os.path.abspath(os.path.dirname(HERE))  # рабочая папка проекта


def _ev(event, session, workspace=WORK, ts="2026-12-03T11:05:18.000Z"):
    return {"timestamp": ts, "level": "info", "event": event,
            "sessionId": session,
            "context": {"mcpServerName": "unica",
                        "workspaceKey": workspace,
                        "mcpConnectionId": "conn-1"}}


def _log(path, events):
    with open(path, "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


tmp = tempfile.mkdtemp(prefix="unica-session-")

# --- 1. connected в активной сессии + workspaceKey → OK ---
p1 = os.path.join(tmp, "log1.jsonl")
_log(p1, [_ev("mcp.server.connected", ACTIVE)])
lines = preflight._check_unica_session(WORK, log_path=p1, session_id=ACTIVE)
joined = "\n".join(lines)
run("session-connected-ok", "OK" in joined and "Unica session" in joined
    and "FAIL" not in joined)

# --- 2. connected в другой сессии → FAIL ---
p2 = os.path.join(tmp, "log2.jsonl")
_log(p2, [_ev("mcp.server.connected", OTHER)])
lines = preflight._check_unica_session(WORK, log_path=p2, session_id=ACTIVE)
joined = "\n".join(lines)
run("session-other-session-fail", "FAIL" in joined and "Unica session" in joined)

# --- 3. connected + closed после → FAIL ---
p3 = os.path.join(tmp, "log3.jsonl")
_log(p3, [_ev("mcp.server.connected", ACTIVE, ts="2026-12-03T11:05:18.000Z"),
          _ev("mcp.server.closed", ACTIVE, ts="2026-12-03T11:06:00.000Z")])
lines = preflight._check_unica_session(WORK, log_path=p3, session_id=ACTIVE)
joined = "\n".join(lines)
run("session-closed-after-fail", "FAIL" in joined and "Unica session" in joined)

# --- 4. событий нет → FAIL ---
p4 = os.path.join(tmp, "log4.jsonl")
_log(p4, [_ev("mcp.server.connected", ACTIVE,
              workspace="other-workspace")])  # не наша папка
lines = preflight._check_unica_session(WORK, log_path=p4, session_id=ACTIVE)
joined = "\n".join(lines)
run("session-no-match-fail", "FAIL" in joined and "Unica session" in joined)

# --- 4b. вообще пусто → FAIL ---
p4b = os.path.join(tmp, "log4b.jsonl")
_log(p4b, [])
lines = preflight._check_unica_session(WORK, log_path=p4b, session_id=ACTIVE)
joined = "\n".join(lines)
run("session-empty-log-fail", "FAIL" in joined and "Unica session" in joined)

# --- 5. нет evidence активной сессии ZCode → INCOMPLETE и блокер ---
p5 = os.path.join(tmp, "log5.jsonl")
_log(p5, [_ev("mcp.server.connected", ACTIVE)])
with mock.patch.dict(os.environ, {"ZCODE_SESSION_ID": ""}):
    lines = preflight._check_unica_session(WORK, log_path=p5, session_id=None)
joined = "\n".join(lines)
run("session-no-id-incomplete-blocker", "INCOMPLETE" in joined and "Unica session" in joined
    and "FAIL" not in joined)

# в реестре строка обязательна (required=True → блокер)
preflight._reset_results()
with mock.patch.dict(os.environ, {"ZCODE_SESSION_ID": ""}):
    lines_h = preflight._check_unica_session(WORK, log_path=p5, session_id=None)
run("session-no-id-required",
    any(r["required"] for r in preflight._RESULTS if r["name"] == "Unica session"))

# --- 6. относительный --work (регрессия: normpath('.') не совпадает с
#     workspaceKey из лога) → абсолютизация через _work_folder_resolved ---
p6 = os.path.join(tmp, "log6.jsonl")
_log(p6, [_ev("mcp.server.connected", ACTIVE)])
cwd_before = os.getcwd()
os.chdir(os.path.dirname(WORK))
try:
    rel = os.path.basename(WORK)
    lines = preflight._check_unica_session(rel, log_path=p6, session_id=ACTIVE)
finally:
    os.chdir(cwd_before)
joined = "\n".join(lines)
run("session-relative-work-ok", "OK" in joined and "FAIL" not in joined)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)