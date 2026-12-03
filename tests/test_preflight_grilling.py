# -*- coding: utf-8 -*-
"""Preflight-уровень проверки grilling (PF-08).

Проверяется именно интерфейс _grilling_runtime_check (строка + статус
CheckResult), а не только внутренние механизмы bootstrap.verify_grilling
(это покрыто test_bootstrap.py). Маньфактура: синтетический корень рантайма
с манифестом и grilling-каталогом; verify_grilling инъектируется для
сценариев ok/invalid (состав 2 файлов проверяется на уровне bootstrap).

Сценарии (полный комплект в порядке негативы → позитивы):
- full + grilling на месте (verify OK) → OK;
- full + grilling повреждён (verify FAIL) → FAIL + ДЕЙСТВИЕ;
- full + grilling отсутствует → FAIL + ДЕЙСТВИЕ;
- no-grilling + grilling отсутствует → WARN, НЕ FAIL;
- unknown (старый манифест, без install.mode) + grilling отсутствует → WARN, НЕ FAIL;
- ошибка при чтении рантайма → FAIL + ДЕЙСТВИЕ (не падение).
"""
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(HERE, "..", ".zcode", "skills",
                                       "tz-rezultat-hz", "scripts"))
SKILL = os.path.abspath(os.path.join(HERE, "..", ".zcode", "skills",
                                     "tz-rezultat-hz"))
sys.path.insert(0, SKILL)
sys.path.insert(0, SCRIPTS)

import bootstrap  # noqa: E402
import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _mk_root(tmp, mode, with_grilling=True, ver="vtest-grilling"):
    """Синтетический рантайм: <tmp>/<ver>/grilling + манифест."""
    ver_dir = os.path.join(tmp, ver)
    os.makedirs(ver_dir, exist_ok=True)
    if with_grilling:
        g = os.path.join(ver_dir, "grilling")
        os.makedirs(os.path.join(g, "agents"), exist_ok=True)
        with open(os.path.join(g, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("# grilling\n")
        with open(os.path.join(g, "agents", "openai.yaml"), "w",
                  encoding="utf-8") as f:
            f.write("name: grilling\n")
    manifest = {"active": {"python": ver}}
    if mode is not None:
        manifest["install"] = {"mode": mode}
    with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    return tmp


def _check(tmp, verify=None):
    """_grilling_runtime_check с синтетическим корнем (без реального рантайма).

    Возвращает (stdout, blocking): stdout — как в продакшене (печатные
    строки и регистрация в реестре), blocking — обязательные блокирующие
    результаты (required FAIL/INCOMPLETE/SKIP) после сброса реестра.
    """
    orig_resolve = bootstrap._resolve_root
    orig_verify = bootstrap.verify_grilling
    bootstrap._resolve_root = lambda *a, **k: tmp
    if verify is not None:
        bootstrap.verify_grilling = verify
    preflight._reset_results()
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            preflight._grilling_runtime_check()
    finally:
        bootstrap._resolve_root = orig_resolve
        bootstrap.verify_grilling = orig_verify
    return buf.getvalue(), list(preflight._blocking_results())


# --- full + grilling на месте (verify OK) → OK ────────────────────────────
tmp = tempfile.mkdtemp(prefix="gr-ok-")
_mk_root(tmp, "full")
out, blocking = _check(tmp, verify=lambda *a, **k: (True, "ok: 2 файл(ов)"))
run("full+present+verify-ok → OK", "[OK  ]" in out and "grilling" in out
    and "FAIL" not in out and not blocking)

# --- full + grilling повреждён (verify FAIL) → FAIL + ДЕЙСТВИЕ ────────────
tmp = tempfile.mkdtemp(prefix="gr-bad-")
_mk_root(tmp, "full")
out, blocking = _check(tmp, verify=lambda *a, **k: (False, "хэш не совпадает"))
run("full+present+verify-fail → FAIL + ДЕЙСТВИЕ",
    "[FAIL]" in out and "ДЕЙСТВИЕ" in out and bool(blocking))

# --- full + отсутствует (verify не вызывается: каталог нет) → FAIL ───────
tmp = tempfile.mkdtemp(prefix="gr-miss-")
_mk_root(tmp, "full", with_grilling=False)
out, blocking = _check(tmp)
run("full+absent → FAIL + ДЕЙСТВИЕ",
    "[FAIL]" in out and "ДЕЙСТВИЕ" in out and bool(blocking))

# --- explicit отказ: no-grilling + отсутствует → WARN, НЕ FAIL ───────────
tmp = tempfile.mkdtemp(prefix="gr-nog-")
_mk_root(tmp, "no-grilling", with_grilling=False)
out, blocking = _check(tmp)
run("no-grilling+absent → WARN, не FAIL",
    "[WARN]" in out and "FAIL" not in out and "ДЕЙСТВИЕ" in out and not blocking)

# --- старый манифест (без install) + отсутствует → WARN, НЕ FAIL ─────────
tmp = tempfile.mkdtemp(prefix="gr-old-")
_mk_root(tmp, None, with_grilling=False)
out, blocking = _check(tmp)
run("unknown-manifest+absent → WARN, не FAIL",
    "[WARN]" in out and "FAIL" not in out and "ДЕЙСТВИЕ" in out and not blocking)

# --- старый манифест + повреждён → WARN, не FAIL ─────────────────────────
tmp = tempfile.mkdtemp(prefix="gr-old-bad-")
_mk_root(tmp, None)
out, blocking = _check(tmp, verify=lambda *a, **k: (False, "хэш не совпадает"))
run("unknown-manifest+present+verify-fail → WARN, не FAIL",
    "[WARN]" in out and "FAIL" not in out and not blocking)

# --- проверка рантайма падает → FAIL, не исключение ──────────────────────
preflight._reset_results()
orig_resolve = bootstrap._resolve_root
bootstrap._resolve_root = lambda *a, **k: (_ for _ in ()).throw(
    RuntimeError("нет рантайма"))
buf = io.StringIO()
try:
    with redirect_stdout(buf):
        preflight._grilling_runtime_check()
finally:
    bootstrap._resolve_root = orig_resolve
out = buf.getvalue()
run("resolve-error → FAIL, не падение",
    "[FAIL]" in out and "ДЕЙСТВИЕ" in out and bool(preflight._blocking_results()))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
