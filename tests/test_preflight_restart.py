# -*- coding: utf-8 -*-
"""Тест preflight-restart-check (2026-11-22): preflight сам отвечает на
вопрос «нужен ли перезапуск ZCode» — проверка связки плагин↔клиент.

Дефект sess_b6a7f172: агент советовал «перезапустите ZCode» без
оснований. Механизм: скриптовый вердикт; единственная легитимная причина
рестарта — FAIL связки (не подключён / версия кэша ≠ заявленной).

Негатив: unica нет в config.json → FAIL «перезапусти ZCode после
установки»; версия кэша ≠ → FAIL «обновление не применено».
Позитив: валидная связка → [OK] «перезапуск не требуется».
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def make_env(unica_in_config=True, cache_version="0.13.0", declared="0.13.0"):
    base = tempfile.mkdtemp(prefix="unica-link-")
    cache = os.path.join(base, "cache", "unica", "unica", cache_version)
    os.makedirs(cache)
    open(os.path.join(cache, "runtime-manifest.json"), "w", encoding="utf-8").write(
        json.dumps({"pluginVersion": cache_version}))
    # command — существующий файл с версией в пути (unica/<ver>--sha)
    cmd_dir = os.path.join(base, "runtimes", "unica", "%s--e2150f" % declared,
                           "win-x64", "bin", "win-x64")
    os.makedirs(cmd_dir, exist_ok=True)
    command = os.path.join(cmd_dir, "unica.exe")
    open(command, "wb").write(b"fake-unica")
    cfg = os.path.join(base, "config.json")
    plugins = {"enabledPlugins": {"unica@unica": True}} if unica_in_config else {}
    mcp = ({"servers": {"unica": {"command": command}}}
           if unica_in_config else {})
    json.dump({"plugins": plugins, "mcp": mcp,
               "_declared_version": declared}, open(cfg, "w", encoding="utf-8"))
    return base, cfg


def verdict(base, cfg):
    lines, _ok = preflight._check_unica_plugin_link(
        plugin_base=os.path.join(base, "cache", "unica", "unica"),
        config_path=cfg)
    joined = "\n".join(lines)
    tags = [ln.split("]")[0].strip("[").strip() for ln in lines if ln.startswith("[")]
    return joined, tags


base, cfg = make_env(unica_in_config=False)
joined, tags = verdict(base, cfg)
run("not-configured-fail", "FAIL" in tags and
    "перезапусти ZCode после установки" in joined)

base, cfg = make_env(cache_version="0.12.9", declared="0.13.0")
joined, tags = verdict(base, cfg)
run("version-mismatch-fail", "FAIL" in tags and
    "обновление не применено" in joined)

base, cfg = make_env()
joined, tags = verdict(base, cfg)
run("valid-ok-no-restart", "OK" in tags and "перезапуск не требуется" in joined)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
