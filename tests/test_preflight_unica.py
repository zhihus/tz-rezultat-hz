# -*- coding: utf-8 -*-
"""Тесты check_unica (preflight) + ассоциация конфигурации (find_config).

Покрытые механизмы:
- кэш плагина: отсутствует → FAIL + ДЕЙСТВИЕ; на месте → OK;
- кэш рантайма: цел (OK), рассинхрон .ready.json без бинарника (FAIL),
  хеш-несовпадение (FAIL);
- v8project.yaml: валидный (OK), мёртвый путь (FAIL);
- сеть/прокси: инъекция (прямой OK / прокси найден);
- find_config: _derive_main_ext (main/ext из находок).

Негативные кейсы идут первыми (до фикса они падали бы), затем позитивные.
"""
import hashlib
import json
import os
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(HERE, "..", ".zcode", "skills",
                                       "tz-rezultat-hz", "scripts"))
sys.path.insert(0, SCRIPTS)

import preflight  # noqa: E402
import find_config as fc  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


TARGET = preflight._unica_target()
# хеш фиктивного бинарника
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
    """Кэш плагина: <base>/9.9.9/{.mcp.json,manifest,bootstrap}.
    Возвращает (plugin_base, plugin_root): plugin_base — каталог с
    версиями (то, что передаётся как plugin_base)."""
    root = os.path.join(base, "9.9.9")
    os.makedirs(root, exist_ok=True)
    open(os.path.join(root, ".mcp.json"), "w").write("{}")
    with open(os.path.join(root, "runtime-manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(_manifest(), f)
    boot_dir = os.path.join(root, "bootstrap", "bin", TARGET)
    os.makedirs(boot_dir, exist_ok=True)
    boot_exe = ("unica-bootstrap.exe" if TARGET == "win-x64"
                else "unica-bootstrap")
    open(os.path.join(boot_dir, boot_exe), "wb").write(b"fake-bootstrap")
    return base, root


def _sess_mock():
    """Мок живой сессии: тесты проверяют кэш/рантайм/сеть, а не сессию
    (сессия покрыта отдельно в test_unica_session_check.py)."""
    return mock.patch.object(
        preflight, "_check_unica_session",
        lambda *a, **k: [preflight._line(preflight._OK, "Unica session",
                                         "mocked")])


def _mk_runtime(runtime_base, present=True, correct_hash=True):
    """Кэш рантайма: <runtime_base>/unica/9.9.9--abc123def456/<target>/..."""
    art_dir = os.path.join(runtime_base, "unica", "9.9.9--abc123def456", TARGET)
    bin_dir = os.path.join(art_dir, "bin", TARGET)
    os.makedirs(bin_dir, exist_ok=True)
    open(os.path.join(art_dir, ".ready.json"), "w").write("{}")
    if present:
        content = BIN_CONTENT if correct_hash else b"corrupted"
        with open(os.path.join(bin_dir, "unica.exe"), "wb") as f:
            f.write(content)
    return art_dir


# --- 1. кэш плагина отсутствует → FAIL + ДЕЙСТВИЕ -------------------------
empty_base = tempfile.mkdtemp(prefix="unica-noplugin-")
out = " ".join(preflight.check_unica(tempfile.mkdtemp(prefix="unica-work-"),
                                     plugin_base=empty_base,
                                     do_handshake=False))
run("plugin-missing-fail", "FAIL" in out and "ДЕЙСТВИЕ" in out
    and "Unica" in out)

# --- 2. полный кэш → OK по плагину и рантайму -----------------------------
base = tempfile.mkdtemp(prefix="unica-full-")
rt = tempfile.mkdtemp(prefix="unica-rt-")
plugin_base, _ = _mk_plugin(base)
_mk_runtime(rt, present=True, correct_hash=True)
work = tempfile.mkdtemp(prefix="unica-work-")
with _sess_mock():
    out = " ".join(preflight.check_unica(work, plugin_base=plugin_base,
                                         runtime_base=rt, do_handshake=False,
                                         network=(None, [])))
run("full-cache-ok", "OK" in out and "FAIL" not in out
    and "Unica runtime" in out)
run("runtime-verified", "проверено" in out)

# --- 3. рассинхрон: .ready.json есть, бинарника нет → FAIL -----------------
rt2 = tempfile.mkdtemp(prefix="unica-desync-")
_mk_runtime(rt2, present=False)  # .ready.json создан, бинарника нет
with _sess_mock():
    out = " ".join(preflight.check_unica(work, plugin_base=plugin_base,
                                         runtime_base=rt2, do_handshake=False,
                                         network=(None, [])))
run("desync-fail", "FAIL" in out and ("рассинхрон" in out
                                      or "отсутствует" in out))

# --- 4. хеш-несовпадение → FAIL -------------------------------------------
rt3 = tempfile.mkdtemp(prefix="unica-badhash-")
_mk_runtime(rt3, present=True, correct_hash=False)
with _sess_mock():
    out = " ".join(preflight.check_unica(work, plugin_base=plugin_base,
                                         runtime_base=rt3, do_handshake=False,
                                         network=(None, [])))
run("hash-mismatch-fail", "FAIL" in out and "хеш не совпадает" in out)

# --- 5. v8project.yaml: валидный путь → OK --------------------------------
work_v = tempfile.mkdtemp(prefix="unica-v8ok-")
cf = os.path.join(work_v, "cf"); os.makedirs(cf)
with open(os.path.join(work_v, "v8project.yaml"), "w", encoding="utf-8") as f:
    f.write("workPath: 'build'\nformat: DESIGNER\nsource-set:\n"
            "  - name: main\n    type: CONFIGURATION\n"
            "    path: '%s'\n" % cf.replace(os.sep, "/"))
out = " ".join(preflight._check_unica_v8project(work_v))
run("v8project-ok", "OK" in out and "валидны" in out)

# --- 6. v8project.yaml: мёртвый путь → FAIL --------------------------------
work_d = tempfile.mkdtemp(prefix="unica-v8dead-")
with open(os.path.join(work_d, "v8project.yaml"), "w", encoding="utf-8") as f:
    f.write("workPath: 'build'\nformat: DESIGNER\nsource-set:\n"
            "  - name: main\n    type: CONFIGURATION\n"
            "    path: '/nonexistent/cf'\n")
out = " ".join(preflight._check_unica_v8project(work_d))
run("v8project-dead-fail", "FAIL" in out and "не существует" in out)

# --- 7. v8project.yaml: относительный путь от рабочей папки ----------------
work_r = tempfile.mkdtemp(prefix="unica-v8rel-")
rel_cf = os.path.join(work_r, "sub", "cf"); os.makedirs(rel_cf)
with open(os.path.join(work_r, "v8project.yaml"), "w", encoding="utf-8") as f:
    f.write("source-set:\n  - name: main\n    type: CONFIGURATION\n"
            "    path: 'sub/cf'\n")
out = " ".join(preflight._check_unica_v8project(work_r))
run("v8project-relative-ok", "OK" in out)

# --- 8. сеть/прокси: инъекция «прямой OK» ---------------------------------
with _sess_mock():
    out = " ".join(preflight.check_unica(work, plugin_base=base,
                                         runtime_base=rt, do_handshake=False,
                                         network=(None,
                                                 [preflight._line(
                                                     preflight._OK,
                                                     "Unica network",
                                                     "прямой HTTPS")])))
run("network-injected", "FAIL" not in out)

# --- 9. find_config._derive_main_ext ---------------------------------------
root = tempfile.mkdtemp(prefix="fc-derive-")
cf = os.path.join(root, "myapp", "cf"); os.makedirs(cf)
cfe = os.path.join(root, "myapp", "cfe"); os.makedirs(cfe)
open(os.path.join(cf, "x.txt"), "w").write("x")
main, ext = fc._derive_main_ext([os.path.join(cf, "x.txt")])
run("derive-main-ext", main == os.path.abspath(cf)
    and ext == os.path.abspath(cfe))

# =============================================================================
# W06R: manifest-driven full closure — multi-artifact (>=3), declared-version
# selection, stale version, SHA mismatch, exit-0 false success, workspace purity
# =============================================================================
_W06R_TARGET = preflight._unica_target()
_W06R_MAIN = "fake-unica-binary-w06r"
_W06R_MAIN_SHA = hashlib.sha256(_W06R_MAIN.encode()).hexdigest()
_W06R_BSL = b"bsl-analyzer-binary"
_W06R_BSL_SHA = hashlib.sha256(_W06R_BSL).hexdigest()
_W06R_V8 = b"v8-runner-binary"
_W06R_V8_SHA = hashlib.sha256(_W06R_V8).hexdigest()


def _w06r_manifest():
    return {
        "pluginVersion": "9.9.9",
        "artifacts": {
            "unica": {
                "version": "1.2.3",
                "targets": {_W06R_TARGET: {
                    "asset": {"sha256": "asset-unica-sha"},
                    "files": [{"path": "bin/%s/unica.exe" % _W06R_TARGET,
                               "sha256": _W06R_MAIN_SHA}],
                }},
            },
            "bsl-analyzer": {
                "version": "2.0.0",
                "targets": {_W06R_TARGET: {
                    "asset": {"sha256": "asset-bsl-sha"},
                    "files": [{"path": "bin/%s/bsl-analyzer" % _W06R_TARGET,
                               "sha256": _W06R_BSL_SHA}],
                }},
            },
            "v8-runner": {
                "version": "3.1.4",
                "targets": {_W06R_TARGET: {
                    "asset": {"sha256": "asset-v8-sha"},
                    "files": [{"path": "bin/%s/v8-runner" % _W06R_TARGET,
                               "sha256": _W06R_V8_SHA}],
                }},
            },
        },
    }


def _w06r_mk(base, rt, present=None, files=None):
    """Plugin (кэш) + runtime root. present: {artifact: bool}.
    files: {artifact: (rel_path, content_bytes)} — переопределение фиктивного
    содержимого/пути файла (для SHA-mismatch)."""
    root = os.path.join(base, "9.9.9")
    os.makedirs(root, exist_ok=True)
    open(os.path.join(root, ".mcp.json"), "w").write("{}")
    with open(os.path.join(root, "runtime-manifest.json"), "w", encoding="utf-8") as f:
        json.dump(_w06r_manifest(), f)
    boot_dir = os.path.join(root, "bootstrap", "bin", _W06R_TARGET)
    os.makedirs(boot_dir, exist_ok=True)
    boot_exe = ("unica-bootstrap.exe" if _W06R_TARGET == "win-x64"
                else "unica-bootstrap")
    open(os.path.join(boot_dir, boot_exe), "wb").write(b"fake-bootstrap")
    spec = {
        "unica": ("1.2.3--asset-unica-sha", "bin/%s/unica.exe" % _W06R_TARGET, _W06R_MAIN.encode()),
        "bsl-analyzer": ("2.0.0--asset-bsl-sha", "bin/%s/bsl-analyzer" % _W06R_TARGET, _W06R_BSL),
        "v8-runner": ("3.1.4--asset-v8-sha", "bin/%s/v8-runner" % _W06R_TARGET, _W06R_V8),
    }
    for name, (dir_ver, rel, content) in spec.items():
        art_dir = os.path.join(rt, name, dir_ver, _W06R_TARGET)
        os.makedirs(os.path.join(art_dir, os.path.dirname(rel)), exist_ok=True)
        open(os.path.join(art_dir, ".ready.json"), "w").write("{}")
        want = present.get(name, True) if present is not None else True
        if not want:
            continue
        if files and name in files:
            rel2, content2 = files[name]
        else:
            rel2, content2 = rel, content
        with open(os.path.join(art_dir, rel2), "wb") as f:
            f.write(content2)
    return root


# w06r-1. Полный многоартефактный кэш (3 артефакта) → OK, сеть/prefetch не вызываются
base = tempfile.mkdtemp(prefix="w06r-full-")
rt = tempfile.mkdtemp(prefix="w06r-full-rt-")
plugin_root = _w06r_mk(base, rt)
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
run("w06r-multiartifact-ready-ok", not calls and "FAIL" not in out
    and "unica v1.2.3" in out and "bsl-analyzer v2.0.0" in out
    and "v8-runner v3.1.4" in out)

# w06r-2. Основной бинарник есть, доп. артефакты отсутствуют → один prefetch
base = tempfile.mkdtemp(prefix="w06r-partial-")
rt = tempfile.mkdtemp(prefix="w06r-partial-rt-")
plugin_root = _w06r_mk(base, rt, present={"unica": True, "bsl-analyzer": False, "v8-runner": False})
prefetch_calls = []
_orig_prefetch = preflight._unica_prefetch


def _prefetch_install_extras(plugin_root, target, proxied):
    prefetch_calls.append(1)
    spec = {
        "bsl-analyzer": ("2.0.0--asset-bsl-sha", "bin/%s/bsl-analyzer" % _W06R_TARGET, _W06R_BSL),
        "v8-runner": ("3.1.4--asset-v8-sha", "bin/%s/v8-runner" % _W06R_TARGET, _W06R_V8),
    }
    for name, (dir_ver, rel, content) in spec.items():
        art_dir = os.path.join(rt, name, dir_ver, _W06R_TARGET)
        os.makedirs(os.path.join(art_dir, os.path.dirname(rel)), exist_ok=True)
        with open(os.path.join(art_dir, rel), "wb") as f:
            f.write(content)
    return True


preflight._unica_prefetch = _prefetch_install_extras
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _w06r_manifest(), runtime_base=rt,
        network=("http://127.0.0.1:1", [])))
finally:
    preflight._unica_prefetch = _orig_prefetch
run("w06r-partial-single-prefetch-full-verify",
    prefetch_calls == [1] and "ИСПРАВЛЕНО" in out and "FAIL" not in out
    and "bsl-analyzer" in out and "v8-runner" in out)

# w06r-3. bootstrap exit 0, но доп. файл не установлен → FAIL, без ИСПРАВЛЕНО
base = tempfile.mkdtemp(prefix="w06r-false-")
rt = tempfile.mkdtemp(prefix="w06r-false-rt-")
plugin_root = _w06r_mk(base, rt, present={"unica": True, "bsl-analyzer": False, "v8-runner": False})
_orig_prefetch = preflight._unica_prefetch
preflight._unica_prefetch = lambda *a, **k: True
try:
    out = " ".join(preflight._runtime_cache_slice(
        plugin_root, _w06r_manifest(), runtime_base=rt,
        network=("http://127.0.0.1:1", [])))
finally:
    preflight._unica_prefetch = _orig_prefetch
run("w06r-exit-zero-incomplete-closure-fail",
    "FAIL" in out and "ИСПРАВЛЕНО" not in out
    and "не прошли повторную проверку" in out
    and "bsl-analyzer" in out)

# w06r-4. stale version каталог не удовлетворяет (1.2.2 при ожидаемой 1.2.3)
import shutil
base = tempfile.mkdtemp(prefix="w06r-stale-")
rt = tempfile.mkdtemp(prefix="w06r-stale-rt-")
plugin_root = _w06r_mk(base, rt)
stale_art = os.path.join(rt, "unica", "1.2.2--asset-unica-sha", _W06R_TARGET)
os.makedirs(os.path.join(stale_art, "bin", _W06R_TARGET), exist_ok=True)
open(os.path.join(stale_art, ".ready.json"), "w").write("{}")
with open(os.path.join(stale_art, "bin", _W06R_TARGET, "unica.exe"), "wb") as f:
    f.write(_W06R_MAIN.encode())
shutil.rmtree(os.path.join(rt, "unica", "1.2.3--asset-unica-sha"))
out_stale = " ".join(preflight._runtime_cache_slice(
    plugin_root, _w06r_manifest(), runtime_base=rt, network=(None, [])))
run("w06r-stale-version-not-satisfied",
    "FAIL" in out_stale and "ИСПРАВЛЕНО" not in out_stale
    and "unica" in out_stale)

# w06r-5. SHA mismatch у доп. артефакта → FAIL хеш
base = tempfile.mkdtemp(prefix="w06r-badsha-")
rt = tempfile.mkdtemp(prefix="w06r-badsha-rt-")
plugin_root = _w06r_mk(base, rt,
                      files={"bsl-analyzer": ("bin/%s/bsl-analyzer" % _W06R_TARGET, b"corrupt-bsl")})
out_badsha = " ".join(preflight._runtime_cache_slice(
    plugin_root, _w06r_manifest(), runtime_base=rt, network=(None, [])))
run("w06r-extra-artifact-sha-mismatch-fail",
    "FAIL" in out_badsha and "хеш не совпадает" in out_badsha
    and "bsl-analyzer" in out_badsha)

# w06r-6. объявленная версия выбирает кэш (не максимум) + отсутствие = (None, None)
base2 = tempfile.mkdtemp(prefix="w06r-select-")
for v in ("9.9.8", "9.9.9"):
    r = os.path.join(base2, v)
    os.makedirs(r)
    with open(os.path.join(r, "runtime-manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"pluginVersion": v, "artifacts": {}}, f)
root_sel, _ = preflight._unica_plugin_root(base2, declared_version="9.9.8")
run("w06r-declared-version-selected",
    root_sel is not None and root_sel.endswith("9.9.8"))
root_missing, _ = preflight._unica_plugin_root(base2, declared_version="7.7.7")
run("w06r-undeclared-version-rejected", root_missing is None)

# w06r-7. workspace не мутируется check_unica (do_handshake=False)
base3 = tempfile.mkdtemp(prefix="w06r-work-")
rt3 = tempfile.mkdtemp(prefix="w06r-work-rt-")
plugin_root3 = _w06r_mk(base3, rt3)
work3 = tempfile.mkdtemp(prefix="w06r-workdir-")
marker = os.path.join(work3, "keep.txt")
open(marker, "w").write("keep")
before = sorted(os.listdir(work3))
with _sess_mock():
    preflight.check_unica(work3, plugin_base=base3, runtime_base=rt3,
                         do_handshake=False, network=(None, []))
run("w06r-workspace-not-mutated", sorted(os.listdir(work3)) == before
    and os.path.isfile(marker))

# w06r-8. при неполном рантайме FAIL-результат блокирует handoff
preflight._reset_results()
preflight._register(preflight._FAIL, "runtime", required=True)
run("w06r-incomplete-runtime-blocks-handoff",
    len(preflight._blocking_results()) >= 1)
preflight._reset_results()

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)