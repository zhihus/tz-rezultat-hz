# -*- coding: utf-8 -*-
"""Регрессии PF-05 (Unica MCP) и PF-12 (сеть отдельно от локального состояния).

PF-05:
- _unica_index_verdict: error → FAIL; isError → FAIL; invalid_state → FAIL;
  пустая сигнатура (без текста и structuredContent) → WARN; валидный
  результат → OK; structuredContent без текста → OK.
- _check_unica_plugin_link: enabledPlugins {"unica@unica": false} → FAIL;
  отсутствие ключа → FAIL; true → OK.
- _unica_plugin_block: живая сессия MCP не проверяется скриптом — в отчёте
  обязана быть строка INCOMPLETE (не [OK]).

PF-12:
- готовая кэш-истека (все артефакты присутствуют, sha совпадает) →
  _check_unica_network НЕ вызывается.
- missing-артефакт → сетевая диагностика вызывается ровно один раз.
"""
import hashlib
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


# --- PF-05: _unica_index_verdict ---
status, why = preflight._unica_index_verdict({"error": {"code": -32602, "message": "bad"}})
run("index-verdict-error-fail", status == "FAIL" and "ошибку" in why)

status, why = preflight._unica_index_verdict(
    {"result": {"isError": True, "content": [{"type": "text", "text": "boom"}]}})
run("index-verdict-iserror-fail", status == "FAIL" and "isError" in why)

status, why = preflight._unica_index_verdict(
    {"result": {"content": [{"type": "text", "text": "invalid_state: v8project.yaml is present but invalid"}]}})
run("index-verdict-invalid-state-fail", status == "FAIL" and "invalid_state" in why)

status, why = preflight._unica_index_verdict({"result": {"content": []}})
run("index-verdict-empty-signature-warn", status == "WARN" and why)

status, why = preflight._unica_index_verdict(
    {"result": {"content": [{"type": "text", "text": "индекс готов"}]}})
run("index-verdict-ok", status == "OK")

status, why = preflight._unica_index_verdict(
    {"result": {"content": [], "structuredContent": {"hits": 3}}})
run("index-verdict-structured-ok", status == "OK")

# --- PF-05: _check_unica_plugin_link (enabledPlugins) ---
tmp = tempfile.mkdtemp(prefix="unica-link-")
cfg_off = os.path.join(tmp, "config-off.json")
with open(cfg_off, "w", encoding="utf-8") as f:
    json.dump({"plugins": {"enabledPlugins": {"unica@unica": False}}}, f)
lines, ok = preflight._check_unica_plugin_link(None, cfg_off)
joined = "\n".join(lines)
run("link-disabled-fail", not ok and "не подключён" in joined)

cfg_missing = os.path.join(tmp, "config-missing.json")
with open(cfg_missing, "w", encoding="utf-8") as f:
    json.dump({"plugins": {"enabledPlugins": {"other@plugin": True}}}, f)
lines, ok = preflight._check_unica_plugin_link(None, cfg_missing)
run("link-no-key-fail", not ok and "не подключён" in "\n".join(lines))

# валидная регистрация: плагин включён + mcp.servers.unica с существующим
# command-файлом (unica-live-session-warmup §1)
cmd_dir = os.path.join(tmp, "runtimes", "unica", "0.13.0--abc",
                       "win-x64", "bin", "win-x64")
os.makedirs(cmd_dir, exist_ok=True)
cmd_file = os.path.join(cmd_dir, "unica.exe")
open(cmd_file, "wb").write(b"fake-unica")
cfg_on = os.path.join(tmp, "config-on.json")
with open(cfg_on, "w", encoding="utf-8") as f:
    json.dump({"plugins": {"enabledPlugins": {"unica@unica": True}},
               "mcp": {"servers": {"unica": {"command": cmd_file}}}}, f)
empty_base = os.path.join(tmp, "cache")
os.makedirs(empty_base, exist_ok=True)
os.makedirs(os.path.join(empty_base, "0.13.0"), exist_ok=True)
lines, ok = preflight._check_unica_plugin_link(empty_base, cfg_on)
run("link-enabled-ok", ok and "плагин подключён" in "\n".join(lines))

# --- PF-05: _unica_plugin_block → INCOMPLETE-строка живой сессии ---
tmp = tempfile.mkdtemp(prefix="unica-block-")
plugin_base = os.path.join(tmp, "cache")
plugin_root = os.path.join(plugin_base, "9.9.9")
os.makedirs(plugin_root, exist_ok=True)
open(os.path.join(plugin_root, ".mcp.json"), "w").write("{}")
with open(os.path.join(plugin_root, "runtime-manifest.json"), "w", encoding="utf-8") as f:
    json.dump({"pluginVersion": "9.9.9", "artifacts": {}}, f)
target = preflight._unica_target()
boot_dir = os.path.join(plugin_root, "bootstrap", "bin", target)
os.makedirs(boot_dir, exist_ok=True)
boot_exe = ("unica-bootstrap.exe" if target == "win-x64"
            else "unica-bootstrap")
open(os.path.join(boot_dir, boot_exe), "wb").write(b"fake-bootstrap")
work = tempfile.mkdtemp(prefix="unica-block-work-")  # без v8project.yaml → без прогрева индекса
buf = io.StringIO()
with redirect_stdout(buf):
    lines = preflight._unica_plugin_block(work, plugin_base=plugin_base,
                                           do_handshake=False)
joined = buf.getvalue()
# unica-live-session-warmup §2/§3: блок проверяет живую сессию (реальная
# строка, не INCOMPLETE) и печатает информационную строку о прогреве.
run("session-checked-not-incomplete",
    "Unica session" in joined and "INCOMPLETE" not in joined
    and "Unica warmup" in joined)

# --- PF-12: сеть не вызывается при готовом рантайме ---
tmp = tempfile.mkdtemp(prefix="unica-ready-")
rt_base = os.path.join(tmp, "runtime")
content = b"fake-binary"
sha = hashlib.sha256(content).hexdigest()
target = preflight._unica_target()
art_dir = os.path.join(rt_base, "unica", "1.2.3--%s" % "abc", target)
bin_dir = os.path.join(art_dir, "bin", target)
os.makedirs(bin_dir, exist_ok=True)
open(os.path.join(art_dir, ".ready.json"), "w").write("{}")
open(os.path.join(bin_dir, "unica.exe"), "wb").write(content)
manifest = {"pluginVersion": "1.2.3", "artifacts": {"unica": {
    "version": "1.2.3",
    "targets": {target: {
        "asset": {"sha256": "abc"},
        "files": [{"path": "bin/%s/unica.exe" % target, "sha256": sha}],
    }},
}}}

calls = []


def __net__(*a, **kw):
    calls.append(1)
    return None, []


with mock.patch.object(preflight, "_check_unica_network", __net__):
    out = preflight._runtime_cache_slice("root", manifest, runtime_base=rt_base)
run("ready-runtime-no-network-probe", calls == [] and any("OK" in l for l in out))

# missing-артефакт → проба сети вызывается ровно один раз
missing_content = b"corrupt"
manifest_missing = {"pluginVersion": "1.2.3", "artifacts": {"unica": {
    "version": "1.2.3",
    "targets": {target: {
        "asset": {"sha256": "abc"},
        "files": [{"path": "bin/%s/unica.exe" % target, "sha256": hashlib.sha256(missing_content).hexdigest()}],
    }},
}}}
calls2 = []


def __net2__(*a, **kw):
    calls2.append(1)
    return None, ["net-stub"]


with mock.patch.object(preflight, "_check_unica_network", __net2__):
    out2 = preflight._runtime_cache_slice("root", manifest_missing, runtime_base=rt_base)
run("missing-runtime-network-probed", calls2 == [1] and "net-stub" in "\n".join(out2))

# =============================================================================
# W06R: единый runtime root для Preflight/bootstrap/MCP + declared version из config
# =============================================================================
_w06r_tmp = tempfile.mkdtemp(prefix="w06r-mcp-")
_w06r_rt = os.path.join(_w06r_tmp, "runtime-cache")
_w06r_cmd_dir = os.path.join(_w06r_rt, "unica", "1.2.3--abc", "win-x64", "bin", "win-x64")
os.makedirs(_w06r_cmd_dir, exist_ok=True)
_w06r_cmd = os.path.join(_w06r_cmd_dir, "unica.exe")
open(_w06r_cmd, "wb").write(b"fake-unica")
_w06r_cfg = os.path.join(_w06r_tmp, "config.json")
with open(_w06r_cfg, "w", encoding="utf-8") as f:
    json.dump({
        "plugins": {"enabledPlugins": {"unica@unica": {"version": "1.2.3"}}},
        "mcp": {"servers": {"unica": {
            "command": _w06r_cmd,
            "env": {"UNICA_RUNTIME_CACHE_DIR": _w06r_rt},
        }}},
    }, f)

run("w06r-mcp-declared-version-from-config",
    preflight._unica_declared_version(_w06r_cfg) == "1.2.3")
run("w06r-mcp-effective-runtime-root-from-config",
    os.path.normpath(preflight._unica_runtime_base(_w06r_cfg)) == os.path.normpath(_w06r_rt))
run("w06r-mcp-command-from-config",
    os.path.normpath(preflight._unica_mcp_command(_w06r_cfg)) == os.path.normpath(_w06r_cmd))

_ev = preflight._unica_runtime_root_evidence(_w06r_rt, _w06r_cfg)
run("w06r-mcp-root-agreement-ok",
    _ev is not None and _ev[0] == preflight._OK and "согласован" in _ev[1])

_other_rt = os.path.join(_w06r_tmp, "other-root")
os.makedirs(_other_rt, exist_ok=True)
_ev_warn = preflight._unica_runtime_root_evidence(_other_rt, _w06r_cfg)
run("w06r-mcp-root-mismatch-warn",
    _ev_warn is not None and _ev_warn[0] == preflight._WARN and "не лежит под" in _ev_warn[1])

_cfg_no_cmd = os.path.join(_w06r_tmp, "config-no-cmd.json")
with open(_cfg_no_cmd, "w", encoding="utf-8") as f:
    json.dump({"mcp": {"servers": {"unica": {"env": {}}}}}, f)
run("w06r-mcp-no-command-evidence-none",
    preflight._unica_runtime_root_evidence(_w06r_rt, _cfg_no_cmd) is None)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
