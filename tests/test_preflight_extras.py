# -*- coding: utf-8 -*-
"""9.1: error-path тесты check_settings и check_projects."""
import os
import sys
import tempfile
import contextlib
import io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def captured(fn, *a, **k):
    names = []
    orig = preflight._line
    def spy(status, label, text):
        names.append((status, label, text))
        return "x"
    preflight._line = spy
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            out = fn(*a, **k)
        lines = list(out or []) if isinstance(out, list) else []
    finally:
        preflight._line = orig
    joined = " ".join(str(x) for x in names + lines)
    return names, joined


# 1. check_settings: нет файла → WARN
with tempfile.TemporaryDirectory() as td:
    _, joined = captured(preflight.check_settings, td)
    run("settings-missing-warn", "нет settings.yaml" in joined)

# 2. check_settings: битый YAML → WARN, не исключение
with tempfile.TemporaryDirectory() as td:
    with open(os.path.join(td, "settings.yaml"), "w", encoding="utf-8") as f:
        f.write("settings:\n  : : [broken\n")
    _, joined = captured(preflight.check_settings, td)
    run("settings-broken-warn", "не читается" in joined)

# 3. check_settings: валидный файл → [OK]
with tempfile.TemporaryDirectory() as td:
    with open(os.path.join(td, "settings.yaml"), "w", encoding="utf-8") as f:
        f.write("settings:\n  verify_report: on\n")
    _, joined = captured(preflight.check_settings, td)
    run("settings-ok", "verify_report=" in joined)

# 4. check_projects: неизвестный ключ в проекте → [WARN]
import yaml
with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "projects"), exist_ok=True)
    with open(os.path.join(td, "projects", "projects.yaml"), "w", encoding="utf-8") as f:
        yaml.safe_dump({"projects": [{"name": "demo", "weird_key": 1}]}, f, allow_unicode=True)
    _, joined = captured(preflight.check_projects, td)
    run("projects-unknown-key-warn", "неизвестные ключи" in joined)

# 5. check_projects: нет манифеста → [WARN]
with tempfile.TemporaryDirectory() as td:
    _, joined = captured(preflight.check_projects, td)
    run("projects-missing-yaml-warn", "манифеста нет" in joined)

# 6. check_projects: битый манифест → [FAIL] (PF-13: критическая ошибка
# конфигурации, не WARN — маскировать FAIL нельзя)
with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "projects"), exist_ok=True)
    with open(os.path.join(td, "projects", "projects.yaml"), "w", encoding="utf-8") as f:
        f.write("projects:\n  : : [broken\n")
    names, joined = captured(preflight.check_projects, td)
    fail_labels = [label for st, label, _ in names if st == "FAIL"]
    run("projects-broken-fail", "не читается" in joined and fail_labels == ["проект"])

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
