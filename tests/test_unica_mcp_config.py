# -*- coding: utf-8 -*-
"""unica-live-session-warmup §1: preflight проверяет регистрацию MCP-сервера.

`_check_unica_plugin_link` обязан проверять в config.json клиента:
(1) plugins.enabledPlugins["unica@unica"] истинно (существующее);
(2) наличие записи mcp.servers.unica (НОВОЕ);
(3) путь mcp.servers.unica.command существует и является файлом (НОВОЕ);
(4) версия в command совпадает с версией кэша плагина (существующее).
Отсутствие любого из пунктов → [FAIL] (не [WARN], не зелёный статус).
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _cfg(path, mcp_servers=None):
    cfg = {"plugins": {"enabledPlugins": {"unica@unica": True}}}
    if mcp_servers is not None:
        cfg["mcp"] = {"servers": mcp_servers}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return path


def _cache(base, version):
    os.makedirs(os.path.join(base, version), exist_ok=True)


def _command(base, version):
    """Путь в стиле рантайм-кэша: .../unica/<ver>--sha/.../unica.exe."""
    d = os.path.join(base, "runtimes", "unica", version + "--abc",
                     "win-x64", "bin", "win-x64")
    os.makedirs(d, exist_ok=True)
    exe = os.path.join(d, "unica.exe")
    open(exe, "wb").write(b"fake-unica")
    return exe


tmp = tempfile.mkdtemp(prefix="unica-mcp-cfg-")


def _cache_fresh(tag, version):
    c = os.path.join(tmp, "cache-" + tag)
    _cache(c, version)
    return c


# --- 1. плагин включён, но mcp.servers.unica отсутствует → FAIL ---
cfg1 = _cfg(os.path.join(tmp, "c1.json"), mcp_servers=None)
lines, ok = preflight._check_unica_plugin_link(_cache_fresh("1", "0.13.0"), cfg1)
joined = "\n".join(lines)
run("mcp-server-absent-fail",
    not ok and "mcp.servers.unica" in joined and "FAIL" in joined)

# --- 2. command → несуществующий файл (версия совпадает) → FAIL ---
cfg2 = _cfg(os.path.join(tmp, "c2.json"),
            mcp_servers={"unica": {"command":
                                   os.path.join(tmp, "nope", "unica.exe")}})
lines, ok = preflight._check_unica_plugin_link(_cache_fresh("2", "0.13.0"), cfg2)
joined = "\n".join(lines)
run("mcp-command-missing-file-fail",
    not ok and "FAIL" in joined and ("несуществующ" in joined or "не существует" in joined))

# --- 3. command → существующий файл, версия ≠ кэш → FAIL ---
cmd3 = _command(tmp, "0.13.0")
cfg3 = _cfg(os.path.join(tmp, "c3.json"),
            mcp_servers={"unica": {"command": cmd3}})
lines, ok = preflight._check_unica_plugin_link(_cache_fresh("3", "0.12.0"), cfg3)
joined = "\n".join(lines)
run("mcp-version-mismatch-fail",
    not ok and "FAIL" in joined and "обновление не применено" in joined)

# --- 4. валидная регистрация → OK ---
cmd4 = _command(tmp, "0.13.0")
cfg4 = _cfg(os.path.join(tmp, "c4.json"),
            mcp_servers={"unica": {"command": cmd4}})
lines, ok = preflight._check_unica_plugin_link(_cache_fresh("4", "0.13.0"), cfg4)
joined = "\n".join(lines)
run("mcp-valid-registration-ok",
    ok and "OK" in joined and "Unica link" in joined)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)