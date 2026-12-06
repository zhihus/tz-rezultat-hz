# -*- coding: utf-8 -*-
"""PF-12: готовый локальный рантайм Unica не требует сети (preflight-уровень).

Проверяется контракт _runtime_cache_slice на интерфейсе check_unica:
- локальный рантайм готов → сеть НЕ запрашивается вообще (нет ни строки
  «Unica network», ни вызова _check_unica_network, ни ДЕЙСТВИЯ);
- готовность + .partial → WARN «незавершённая докачка», но сеть НЕ
  запрашивается;
- отсутствие компонента + прокси → prefetch вызывается (инъекция
  _unica_prefetch): успех → ИСПРАВЛЕНО, провал → FAIL + ДЕЙСТВИЕ;
- отсутствие компонента + прокси нет → ДЕЙСТВИЕ, prefetch НЕ вызывается.

Негативные кейсы идут первыми.
"""
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(HERE, "..", ".zcode", "skills",
                                       "tz-rezultat-hz", "scripts"))
sys.path.insert(0, SCRIPTS)

import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


TARGET = preflight._unica_target()
BIN_CONTENT = b"fake-unica-binary"
BIN_SHA = hashlib.sha256(BIN_CONTENT).hexdigest()


def _manifest():
    return {
        "pluginVersion": "9.9.9",
        "artifacts": {
            "unica": {
                "version": "9.9.9",
                "targets": {
                    TARGET: {
                        "asset": {"sha256": "abc123def456"},
                        "files": [
                            {"path": "bin/%s/unica.exe" % TARGET,
                             "sha256": BIN_SHA},
                        ],
                    }
                },
            }
        },
    }


def _mk_plugin(base):
    root = os.path.join(base, "9.9.9")
    os.makedirs(root, exist_ok=True)
    open(os.path.join(root, ".mcp.json"), "w").write("{}")
    with open(os.path.join(root, "runtime-manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(_manifest(), f)
    return root


def _mk_runtime(runtime_base, present=True, correct_hash=True):
    art_dir = os.path.join(runtime_base, "unica", "9.9.9--abc123def456", TARGET)
    bin_dir = os.path.join(art_dir, "bin", TARGET)
    os.makedirs(bin_dir, exist_ok=True)
    open(os.path.join(art_dir, ".ready.json"), "w").write("{}")
    if present:
        content = BIN_CONTENT if correct_hash else b"corrupted"
        with open(os.path.join(bin_dir, "unica.exe"), "wb") as f:
            f.write(content)
    return art_dir


base = tempfile.mkdtemp(prefix="pf12-base-")
plugin_root = _mk_plugin(base)

# --- 1. готовый рантайм: сеть НЕ вызывается вообще ─────────────────────────
rt = tempfile.mkdtemp(prefix="pf12-ready-")
_mk_runtime(rt, present=True, correct_hash=True)
orig_net = preflight._check_unica_network
calls = []


def _net_guard(*a, **k):
    calls.append(1)
    raise AssertionError("_check_unica_network вызван для готового рантайма")


preflight._check_unica_network = _net_guard
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _manifest(), runtime_base=rt, network=None))
finally:
    preflight._check_unica_network = orig_net
run("ready-runtime-no-network-call", not calls and "Unica network" not in out)
run("ready-runtime-ok", "OK" in out and "FAIL" not in out)

# --- 2. готовый рантайм + .partial → WARN, но сеть НЕ вызывается ───────────
partial = os.path.join(rt, ".partial", "unica", "9.9.9--partial")
os.makedirs(partial, exist_ok=True)
open(os.path.join(partial, "leftover"), "w").write("x")
calls.clear()
preflight._check_unica_network = _net_guard
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _manifest(), runtime_base=rt, network=None))
finally:
    preflight._check_unica_network = orig_net
run("ready-with-partial-no-network", not calls
    and "незавершённая докачка" in out and "Unica network" not in out)

# --- 3. prefetch exit=0 + реально установил файл → повторная проверка PASS ---
rt_missing = tempfile.mkdtemp(prefix="pf12-missing-")
_mk_runtime(rt_missing, present=False)  # .ready.json без бинарника
orig_prefetch = preflight._unica_prefetch


def _prefetch_install(*a, **k):
    art_dir = os.path.join(
        rt_missing, "unica", "9.9.9--abc123def456", TARGET)
    bin_dir = os.path.join(art_dir, "bin", TARGET)
    os.makedirs(bin_dir, exist_ok=True)
    with open(os.path.join(bin_dir, "unica.exe"), "wb") as f:
        f.write(BIN_CONTENT)
    return True


preflight._unica_prefetch = _prefetch_install
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _manifest(), runtime_base=rt_missing,
        network=("http://127.0.0.1:1", [])))
finally:
    preflight._unica_prefetch = orig_prefetch
run("prefetch-success-revalidated-no-fail",
    "ИСПРАВЛЕНО" in out and "проверено" in out and "FAIL" not in out)

# --- 4. bootstrap exit=0, но ожидаемый файл отсутствует → не считать исправленным ---
rt_false_success = tempfile.mkdtemp(prefix="pf12-false-success-")
_mk_runtime(rt_false_success, present=False)
preflight._unica_prefetch = lambda *a, **k: True
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _manifest(), runtime_base=rt_false_success,
        network=("http://127.0.0.1:1", [])))
finally:
    preflight._unica_prefetch = orig_prefetch
run("prefetch-exit-zero-with-missing-artifact-stays-fail",
    "FAIL" in out and "ИСПРАВЛЕНО" not in out
    and "не прошли повторную проверку" in out)

# --- 5. отсутствие + прокси + prefetch провален → FAIL + ДЕЙСТВИЕ ─────────
rt_prefetch_fail = tempfile.mkdtemp(prefix="pf12-prefetch-fail-")
_mk_runtime(rt_prefetch_fail, present=False)
preflight._unica_prefetch = lambda *a, **k: False
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _manifest(), runtime_base=rt_prefetch_fail,
        network=("http://127.0.0.1:1", [])))
finally:
    preflight._unica_prefetch = orig_prefetch
run("missing-proxied-prefetch-fail → FAIL + ДЕЙСТВИЕ",
    "FAIL" in out and "bootstrap prefetch завершился ошибкой" in out
    and "агент" in out)

# --- 6. отсутствие + прокси нет → ДЕЙСТВИЕ, prefetch НЕ вызывается ─────────
rt_no_proxy = tempfile.mkdtemp(prefix="pf12-no-proxy-")
_mk_runtime(rt_no_proxy, present=False)
calls.clear()
orig_prefetch = preflight._unica_prefetch


def _prefetch_guard(*a, **k):
    calls.append(1)
    return True


preflight._unica_prefetch = _prefetch_guard
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _manifest(), runtime_base=rt_no_proxy,
        network=(None, [])))
finally:
    preflight._unica_prefetch = orig_prefetch
run("missing-no-proxy → ДЕЙСТВИЕ без prefetch",
    "ДЕЙСТВИЕ" in out and "агент" in out and not calls)

# --- W10: multi-page check, incomplete pagination, ready vs repositoryReady ---
GREEN_PAGE = {"ok": True, "data": {"status": "ok", "ready": True,
                                   "repositoryReady": True,
                                   "readinessState": "complete", "checks": [],
                                   "diagnostics": []},
              "page": {"stoppedBy": "complete"}}
READY_ONLY_PAGE = {"ok": True, "data": {"status": "ok", "ready": True,
                                        "repositoryReady": False,
                                        "readinessState": "complete",
                                        "checks": [], "diagnostics": []},
                    "page": {"stoppedBy": "complete"}}
INCOMPLETE_PAGE = {"ok": True, "data": {"status": "ok", "ready": True,
                                        "repositoryReady": True,
                                        "readinessState": "working",
                                        "checks": [], "diagnostics": []},
                    "page": {"stoppedBy": "cursor"},
                    "nextCursor": "cursor-2"}

run("w10-multipage-both-pages-complete",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]},
                                          [GREEN_PAGE, GREEN_PAGE], True) is True)
run("w10-page-incomplete-stoppedBy-cursor",
    preflight._unica_check_page_complete(INCOMPLETE_PAGE) is False)
run("w10-page-incomplete-stage11-rejected",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]},
                                          [GREEN_PAGE, INCOMPLETE_PAGE], True) is False)
run("w10-ready-alone-not-sufficient",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]},
                                          [READY_ONLY_PAGE], True) is False)
run("w10-ready-and-repository-ready-sufficient",
    preflight._unica_readiness_stage11_ok({"hits": [{"x": 1}]},
                                          [GREEN_PAGE], True) is True)
run("w10-cursor-loop-detected",
    preflight._unica_check_page_has_cursor_loop(
        [{"nextCursor": "abc"}, {"nextCursor": "abc"}]) is True)
run("w10-cursor-loop-not-detected-on-distinct",
    preflight._unica_check_page_has_cursor_loop(
        [{"nextCursor": "a"}, {"nextCursor": "b"}]) is False)

# =============================================================================
# W06R: multi-artifact ready (no network) + post-prefetch full revalidation
# =============================================================================
_W06R_T = preflight._unica_target()
_W06R_BSL = b"bsl-analyzer-w06r"
_W06R_V8 = b"v8-runner-w06r"


def _w06r_manifest():
    return {
        "pluginVersion": "9.9.9",
        "artifacts": {
            "unica": {
                "version": "1.2.3",
                "targets": {_W06R_T: {
                    "asset": {"sha256": "asset-unica-sha"},
                    "files": [{"path": "bin/%s/unica.exe" % _W06R_T,
                               "sha256": hashlib.sha256(BIN_CONTENT).hexdigest()}],
                }},
            },
            "bsl-analyzer": {
                "version": "2.0.0",
                "targets": {_W06R_T: {
                    "asset": {"sha256": "asset-bsl-sha"},
                    "files": [{"path": "bin/%s/bsl-analyzer" % _W06R_T,
                               "sha256": hashlib.sha256(_W06R_BSL).hexdigest()}],
                }},
            },
            "v8-runner": {
                "version": "3.1.4",
                "targets": {_W06R_T: {
                    "asset": {"sha256": "asset-v8-sha"},
                    "files": [{"path": "bin/%s/v8-runner" % _W06R_T,
                               "sha256": hashlib.sha256(_W06R_V8).hexdigest()}],
                }},
            },
        },
    }


def _w06r_mk_plugin(base):
    root = os.path.join(base, "9.9.9")
    os.makedirs(root, exist_ok=True)
    open(os.path.join(root, ".mcp.json"), "w").write("{}")
    with open(os.path.join(root, "runtime-manifest.json"), "w", encoding="utf-8") as f:
        json.dump(_w06r_manifest(), f)
    return root


def _w06r_mk_runtime(rt, excl):
    spec = {
        "unica": ("1.2.3--asset-unica-sha", "bin/%s/unica.exe" % _W06R_T, BIN_CONTENT),
        "bsl-analyzer": ("2.0.0--asset-bsl-sha", "bin/%s/bsl-analyzer" % _W06R_T, _W06R_BSL),
        "v8-runner": ("3.1.4--asset-v8-sha", "bin/%s/v8-runner" % _W06R_T, _W06R_V8),
    }
    for name, (dir_ver, rel, content) in spec.items():
        if name in excl:
            continue
        art_dir = os.path.join(rt, name, dir_ver, _W06R_T)
        os.makedirs(os.path.dirname(os.path.join(art_dir, rel)), exist_ok=True)
        open(os.path.join(art_dir, ".ready.json"), "w").write("{}")
        with open(os.path.join(art_dir, rel), "wb") as f:
            f.write(content)


# w06r-pf12-1. полный многоартефактный кэш: сеть НЕ вызывается, prefetch НЕ вызывается
base = tempfile.mkdtemp(prefix="pf12-w06r-ready-")
rt = tempfile.mkdtemp(prefix="pf12-w06r-ready-rt-")
plugin_root = _w06r_mk_plugin(base)
_w06r_mk_runtime(rt, excl=set())
calls = []
orig_net = preflight._check_unica_network
orig_prefetch = preflight._unica_prefetch


def _net_guard(*a, **k):
    calls.append(1)
    raise AssertionError("сеть вызвана для готового кэша")


def _prefetch_guard(*a, **k):
    calls.append(1)
    return True


preflight._check_unica_network = _net_guard
preflight._unica_prefetch = _prefetch_guard
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _w06r_manifest(), runtime_base=rt, network=None))
finally:
    preflight._check_unica_network = orig_net
    preflight._unica_prefetch = orig_prefetch
run("w06r-pf12-multiartifact-ready-no-network", not calls
    and "FAIL" not in out and "ИСПРАВЛЕНО" not in out)

# w06r-pf12-2. после prefetch пересчитывается весь набор: ранее валидный
# основной файл, перезаписанный prefetch мусором, выявляет FAIL (а не только
# ранее отсутствующие доп. артефакты)
base = tempfile.mkdtemp(prefix="pf12-w06r-full-")
rt = tempfile.mkdtemp(prefix="pf12-w06r-full-rt-")
plugin_root = _w06r_mk_plugin(base)
_w06r_mk_runtime(rt, excl={"bsl-analyzer", "v8-runner"})


def _prefetch_corrupt_main(plugin_root, target, proxied):
    art_dir = os.path.join(rt, "unica", "1.2.3--asset-unica-sha", _W06R_T)
    bin_dir = os.path.join(art_dir, "bin", _W06R_T)
    os.makedirs(bin_dir, exist_ok=True)
    with open(os.path.join(bin_dir, "unica.exe"), "wb") as f:
        f.write(b"corrupted-by-prefetch")
    return True


preflight._unica_prefetch = _prefetch_corrupt_main
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _w06r_manifest(), runtime_base=rt,
        network=("http://127.0.0.1:1", [])))
finally:
    preflight._unica_prefetch = orig_prefetch
run("w06r-pf12-post-prefetch-full-recheck",
    "FAIL" in out and "ИСПРАВЛЕНО" not in out and "unica" in out
    and "хеш не совпадает" in out)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
