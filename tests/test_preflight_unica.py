# -*- coding: utf-8 -*-
"""Тесты check_unica (preflight) + генерация v8project.yaml (find_config).

Покрытые механизмы:
- кэш плагина: отсутствует → FAIL + ДЕЙСТВИЕ; на месте → OK;
- кэш рантайма: цел (OK), рассинхрон .ready.json без бинарника (FAIL),
  хеш-несовпадение (FAIL);
- v8project.yaml: валидный (OK), мёртвый путь (FAIL);
- сеть/прокси: инъекция (прямой OK / прокси найден);
- find_config: _derive_main_ext, _gen_v8project (создание, идемпотентность,
  только main без cfe).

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
out = " ".join(preflight.check_unica(work, plugin_base=plugin_base,
                                     runtime_base=rt2, do_handshake=False,
                                     network=(None, [])))
run("desync-fail", "FAIL" in out and ("рассинхрон" in out
                                      or "отсутствует" in out))

# --- 4. хеш-несовпадение → FAIL -------------------------------------------
rt3 = tempfile.mkdtemp(prefix="unica-badhash-")
_mk_runtime(rt3, present=True, correct_hash=False)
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

# --- 10. find_config._gen_v8project: создание + идемпотентность ------------
work_g = tempfile.mkdtemp(prefix="fc-gen-")
fc._gen_v8project(work_g, [os.path.join(cf, "x.txt")])
gen_path = os.path.join(work_g, "v8project.yaml")
run("gen-created", os.path.isfile(gen_path))
content = open(gen_path, encoding="utf-8").read()
run("gen-content", "workPath: 'build'" in content
    and "type: CONFIGURATION" in content
    and os.path.abspath(cf).replace(os.sep, "/") in content)
# идемпотентность: второй раз — содержимое не меняется
fc._gen_v8project(work_g, [os.path.join(cf, "x.txt")])
content2 = open(gen_path, encoding="utf-8").read()
run("gen-idempotent", content2 == content)

# --- 11. find_config._gen_v8project: только main (без cfe) -----------------
solo = tempfile.mkdtemp(prefix="fc-solo-")
solo_cf = os.path.join(solo, "solo", "cf"); os.makedirs(solo_cf)
open(os.path.join(solo_cf, "a.txt"), "w").write("a")
work_s = tempfile.mkdtemp(prefix="fc-solo-work-")
fc._gen_v8project(work_s, [os.path.join(solo_cf, "a.txt")])
sc = open(os.path.join(work_s, "v8project.yaml"), encoding="utf-8").read()
run("gen-main-only", "type: CONFIGURATION" in sc and "EXTENSION" not in sc)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)