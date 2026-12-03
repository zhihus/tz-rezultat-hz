# -*- coding: utf-8 -*-
"""Preflight-уровень проверки format-agent (PF-09).

Проверяется именно интерфейс check_format_agent (строка + статус в
реестре), а не только verify_format_agent (это покрыто
test_format_agent_upstream.py). Синтетический корень рантайма с манифестом
и формально-установленной копией bundle в <root>/<ver>/format-agent.
Проверки состава и хэша — РЕАЛЬНЫЕ (bundle сверяется с пином).

Сценарии (негативы → позитивы):
- dst существует и валиден → OK;
- dst существует, повреждён → FAIL + ДЕЙСТВИЕ; файл НЕ перезаписывается;
- нет dst, манифест/активная версия отсутствуют → FAIL + ДЕЙСТВИЕ;
- нет dst, источник отсутствовал → FAIL + ДЕЙСТВИЕ;
- нет dst, источник валиден → копия установлена, dst совпадает с источником;
- повторный запуск после установки → OK (идемпотентность).
"""
import hashlib
import io
import json
import os
import shutil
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

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BUNDLE = bootstrap._BUNDLE_FA

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _mk_runtime(tmp, with_src=True, ver="vfa-test"):
    """Синтетический рантайм: <tmp>/manifest.json + <tmp>/<ver>/format-agent."""
    os.makedirs(tmp, exist_ok=True)
    if with_src:
        dst = os.path.join(tmp, ver)
        os.makedirs(os.path.join(dst, "format-agent"), exist_ok=True)
        for rel in bootstrap.FA_FILES:
            src = os.path.join(BUNDLE, rel.replace("/", os.sep))
            dst_f = os.path.join(dst, "format-agent", rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst_f), exist_ok=True)
            shutil.copy2(src, dst_f)
    manifest = {"active": {"python": ver}}
    with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    return tmp, ver


def _check(tmp, work):
    orig_resolve = bootstrap._resolve_root
    bootstrap._resolve_root = lambda *a, **k: tmp
    preflight._reset_results()
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            preflight.check_format_agent(work)
    finally:
        bootstrap._resolve_root = orig_resolve
    return buf.getvalue(), list(preflight._blocking_results())


def _mk_work():
    work = tempfile.mkdtemp(prefix="fa-work-")
    return work


# --- P1: dst существует и валиден → OK ───────────────────────────────────
work = _mk_work()
src_root = tempfile.mkdtemp(prefix="fa-rt-")
_, ver = _mk_runtime(src_root, with_src=True)
dst = os.path.join(work, "format-agent-skill")
shutil.copytree(os.path.join(src_root, ver, "format-agent"), dst)
out, blocking = _check(src_root, work)
run("dst-valid → OK", "[OK  ]" in out and "FAIL" not in out
    and not blocking and os.path.isdir(dst))

# --- P2: dst существует, повреждён → FAIL; файл НЕ перезаписывается ──────
work = _mk_work()
_, ver = _mk_runtime(src_root, with_src=True)
dst = os.path.join(work, "format-agent-skill")
shutil.copytree(os.path.join(src_root, ver, "format-agent"), dst)
target = os.path.join(dst, "main.py")
with open(target, "wb") as f:
    f.write(b"# corrupted by user\n")
out, blocking = _check(src_root, work)
with open(target, "rb") as f:
    preserved = f.read() == b"# corrupted by user\n"
run("dst-corrupted → FAIL + ДЕЙСТВИЕ",
    "[FAIL]" in out and "ДЕЙСТВИЕ" in out and bool(blocking))
run("corrupted dst file not overwritten", preserved and os.path.isfile(target))

# --- P3: нет dst, манифест отсутствует → FAIL ───────────────────────────
work = _mk_work()
empty_root = tempfile.mkdtemp(prefix="fa-empty-")
out, blocking = _check(empty_root, work)
run("no-manifest → FAIL + ДЕЙСТВИЕ",
    "[FAIL]" in out and "ДЕЙСТВИЕ" in out and bool(blocking))

# --- P4: нет dst, источник отсутствует (пустое версионное каталог) → FAIL
work = _mk_work()
src_root = tempfile.mkdtemp(prefix="fa-nosrc-")
os.makedirs(os.path.join(src_root, "vfa-test"), exist_ok=True)
with open(os.path.join(src_root, "manifest.json"), "w",
          encoding="utf-8") as f:
    json.dump({"active": {"python": "vfa-test"}}, f)
out, blocking = _check(src_root, work)
run("no-runtime-src → FAIL + ДЕЙСТВИЕ",
    "[FAIL]" in out and "ДЕЙСТВИЕ" in out and bool(blocking))

# --- P5: нет dst, источник валиден → копия установлена → OK ──────────────
work = _mk_work()
src_root = tempfile.mkdtemp(prefix="fa-ok-")
_, ver = _mk_runtime(src_root, with_src=True, ver="vfa-ok")
out, blocking = _check(src_root, work)
dst = os.path.join(work, "format-agent-skill")
src_files = [os.path.join(src_root, "vfa-ok", "format-agent",
                          rel.replace("/", os.sep)) for rel in bootstrap.FA_FILES]
installed = [os.path.join(dst, rel.replace("/", os.sep)) for rel in bootstrap.FA_FILES]
all_present = all(os.path.isfile(p) for p in installed)
hash_match = all(
    hashlib.sha256(open(src, "rb").read()).hexdigest()
    == hashlib.sha256(open(dst_f, "rb").read()).hexdigest()
    for src, dst_f in zip(src_files, installed))
run("install-from-runtime → OK",
    "[OK  ]" in out and "FAIL" not in out and not blocking)
run("install-from-runtime → files copied", all_present and hash_match)

# --- P6: повторный запуск → OK (идемпотентность, не перезаписывает) ─────
out2, blocking2 = _check(src_root, work)
run("idempotent-second-run → OK",
    "[OK  ]" in out2 and "FAIL" not in out2 and not blocking2)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
