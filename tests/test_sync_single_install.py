# -*- coding: utf-8 -*-
"""Тест «одна установка скилла» (2026-11-22): установленная копия
tz-rezultat-hz всегда ОДНА — ~/.agents/skills/tz-rezultat-hz.

sync_check должен: (а) считать ЕДИНСТВЕННОЙ установкой ~/.agents;
(б) FAIL, если появляется вторая копия (например ~/.zcode/skills/...) —
она рассинхронизирует сессии (дефект: сессия тест-проекта загрузила
старую копию и советовала рестарт).

Негатив: вторая папка существует → FAIL «лишняя копия».
Позитив: только ~/.agents → чисто.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "sync_check.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def run_check(extra_dirs):
    """sync_check с подменой глобальных путей через env-факторинг —
    проверяем функцию _check_single_install напрямую."""
    sys.path.insert(0, os.path.dirname(SC))
    import sync_check
    return sync_check._check_single_install(extra_dirs)


# негатив: вторая установка есть → FAIL
lines, ok = run_check([tempfile.mkdtemp(prefix="tz-rezultat-hz-clone")])
run("clone-fail", not ok and any("лишняя" in l for l in lines))

# позитив: лишних нет → ok
lines2, ok2 = run_check([])
run("single-install-ok", ok2 and not any("лишняя" in l for l in lines2))

fails = [n for n, ok3 in results if not ok3]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
