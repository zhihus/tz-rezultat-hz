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

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)