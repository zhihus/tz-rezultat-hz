# -*- coding: utf-8 -*-
"""Регрессии дефектов критерия 4 W05 (platform tools).

- powershell/wscript: отсутствие программы → WARN (не FAIL), не блокирует,
  не эмитит user-facing сообщение, диагностика + ДЕЙСТВИЕ сохраняются;
- программа присутствует → OK;
- платформенный таргет: Windows x64 → win-x64; Windows ARM64/неизвестная
  архитектура → не win-x64 (None); несоответствие платформы → NOT_APPLICABLE;
- pinned packages: pywin32 только для win-x64;
- host-probes не принимают workspace/проектные пути (нет аргументов).
"""
import contextlib
import io
import inspect
import os
import platform
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def patch_platform(sysname, machine):
    orig_sys, orig_machine = platform.system, platform.machine
    platform.system = lambda: sysname
    platform.machine = lambda: machine
    return orig_sys, orig_machine


def restore_platform(orig):
    platform.system, platform.machine = orig


def capture(fn):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn()
    return buf.getvalue()


def reset_and_capture(fn):
    preflight._reset_results()
    out = capture(fn)
    return out, list(preflight._blocking_results())


# --- 1. Windows x64 → win-x64 (_target и _unica_target) ---
orig = patch_platform("Windows", "AMD64")
try:
    run("Windows x64 → _target win-x64", preflight._target() == "win-x64")
    run("Windows x64 → _unica_target win-x64", preflight._unica_target() == "win-x64")
finally:
    restore_platform(orig)

# --- 2. Windows ARM64/неизвестная архитектура → не win-x64 ---
for machine in ("ARM64", "arm64", "IA64", "x86"):
    orig = patch_platform("Windows", machine)
    try:
        run(f"Windows {machine} → _target не win-x64",
            preflight._target() != "win-x64")
        run(f"Windows {machine} → _unica_target не win-x64",
            preflight._unica_target() != "win-x64")
    finally:
        restore_platform(orig)

# --- 3. Поддерживаемые x64-архитектуры обе ---
for machine in ("AMD64", "x86_64"):
    orig = patch_platform("Windows", machine)
    try:
        run(f"Windows {machine} → win-x64", preflight._target() == "win-x64")
    finally:
        restore_platform(orig)

# --- 4. Линукс/macOS не затронуты ---
orig = patch_platform("Linux", "x86_64")
try:
    run("Linux x86_64 → linux-x64", preflight._target() == "linux-x64")
finally:
    restore_platform(orig)
orig = patch_platform("Darwin", "arm64")
try:
    run("Darwin arm64 → darwin-arm64", preflight._target() == "darwin-arm64")
finally:
    restore_platform(orig)

# --- 5. powershell absent → WARN non-blocking, диагностика+ДЕЙСТВИЕ, без user-message ---
orig_plat = patch_platform("Windows", "AMD64")
orig_which = shutil.which
try:
    shutil.which = lambda _cand: None
    out, blocking = reset_and_capture(preflight.check_powershell)
    run("powershell absent → WARN",
        "[WARN] powershell" in out and "[FAIL] powershell" not in out)
    run("powershell absent → нет блокирующих результатов", not blocking)
    run("powershell absent → ДЕЙСТВИЕ сохранено", "ДЕЙСТВИЕ" in out)
    run("powershell absent → нет [USER_MESSAGE]", "[USER_MESSAGE]" not in out)
finally:
    restore_platform(orig_plat)
    shutil.which = orig_which

# --- 6. wscript absent → WARN non-blocking, диагностика+ДЕЙСТВИЕ, без user-message ---
orig_plat = patch_platform("Windows", "AMD64")
try:
    shutil.which = lambda _cand: None
    out, blocking = reset_and_capture(preflight.check_wscript)
    run("wscript absent → WARN",
        "[WARN] wscript" in out and "[FAIL] wscript" not in out)
    run("wscript absent → нет блокирующих результатов", not blocking)
    run("wscript absent → ДЕЙСТВИЕ сохранено", "ДЕЙСТВИЕ" in out)
    run("wscript absent → нет [USER_MESSAGE]", "[USER_MESSAGE]" not in out)
finally:
    restore_platform(orig_plat)
    shutil.which = orig_which

# --- 7. powershell present → OK ---
orig_plat = patch_platform("Windows", "AMD64")
try:
    shutil.which = lambda cand: "powershell.exe"
    out, blocking = reset_and_capture(preflight.check_powershell)
    run("powershell present → OK", "[OK  ] powershell" in out)
    run("powershell present → имя executable сохранено", "powershell.exe" in out)
    run("powershell present → нет блокирующих результатов", not blocking)
finally:
    restore_platform(orig_plat)
    shutil.which = orig_which

# --- 8. wscript present → OK ---
orig_plat = patch_platform("Windows", "AMD64")
try:
    shutil.which = lambda cand: "wscript.exe"
    out, blocking = reset_and_capture(preflight.check_wscript)
    run("wscript present → OK", "[OK  ] wscript" in out)
    run("wscript present → имя executable сохранено", "wscript.exe" in out)
    run("wscript present → нет блокирующих результатов", not blocking)
finally:
    restore_platform(orig_plat)
    shutil.which = orig_which

# --- 9. Несоответствие платформы → NOT_APPLICABLE ---
orig_plat = patch_platform("Linux", "x86_64")
try:
    out, _ = reset_and_capture(preflight.check_powershell)
    run("powershell on Linux → NOT_APPLICABLE", "NOT_APPLICABLE" in out)
    out, _ = reset_and_capture(preflight.check_wscript)
    run("wscript on Linux → NOT_APPLICABLE", "NOT_APPLICABLE" in out)
finally:
    restore_platform(orig_plat)

# --- 10. pinned packages: pywin32 только для win-x64 ---
orig = patch_platform("Windows", "AMD64")
try:
    run("win-x64 → pywin32 включён",
        "pywin32" in preflight._pinned_default_for())
finally:
    restore_platform(orig)

orig = patch_platform("Linux", "x86_64")
try:
    run("linux-x64 → pywin32 исключён",
        "pywin32" not in preflight._pinned_default_for())
finally:
    restore_platform(orig)

orig = patch_platform("Windows", "ARM64")
try:
    run("Windows ARM64 → pywin32 исключён",
        "pywin32" not in preflight._pinned_default_for())
finally:
    restore_platform(orig)

# --- 11. host-probes не принимают workspace-пути ---
for fname in ("check_powershell", "check_wscript", "check_libreoffice"):
    sig = inspect.signature(getattr(preflight, fname))
    run(f"{fname} не принимает аргументы",
        len(sig.parameters) == 0)
run("check_word_com не принимает work-путь",
    "work" not in [n for n in inspect.signature(preflight.check_word_com).parameters])
run("_target читает только платформу, не workspace",
    "work" not in [n for n in inspect.signature(preflight._target).parameters])

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
