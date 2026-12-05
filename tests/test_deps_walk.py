# -*- coding: utf-8 -*-
"""Тест порядка обхода зависимостей (deps-walk).

- порядок записей файла сохраняется,
- каждая enabled-запись вызывает ровно один dispatch по её имени,
- disabled-запись → [SKIP] и dispatch не вызывается,
- реальный dispatch по именам записей вызывает нужный фрагмент.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import preflight  # noqa: E402
from yaml import safe_dump  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


TMP = tempfile.mkdtemp(prefix="deps-walk-test-")
TEMPLATE = os.path.join(SKILL, "references", "deps.template.ru.yaml")


# соответствие записей шаблону (required/platforms из deps.template.ru.yaml):
# тестовый файл считается валидным только при совпадении с шаблоном (PF-02)
ROW_META = {
    "unica MCP plugin": (True, ["win-x64", "linux-x64", "darwin-arm64"], "A"),
    "unica runtime (unica.exe)": (True, ["win-x64", "linux-x64", "darwin-arm64"], "A"),
    "v8project.yaml (work folder)": (True, ["win-x64", "linux-x64", "darwin-arm64"], "B"),
    "grilling": (True, None, "A"),
    "tz-1c-style": (True, None, "A"),
    "tz-rezultat-hz": (True, None, "A"),
    "tz-rezultat-hz bootstrap (python runtime)": (True, None, "A"),
    "pinned packages: python-docx, PyYAML, PyMuPDF, lxml, pywin32": (True, None, "A"),
    "word COM": (False, ["win-x64"], "A"),
    "libreoffice": (False, None, "A"),
    "powershell": (False, ["win-x64"], "A"),
    "wscript": (False, ["win-x64"], "A"),
}


def mk_ready(rows, name="deps.yaml"):
    p = os.path.join(TMP, name)
    data = {}
    for section, rname, enabled in rows:
        required, platforms, phase = ROW_META[rname]
        entry = {"name": rname, "enabled": enabled, "phase": phase}
        if not required:
            entry["required"] = False
        if platforms:
            entry["platforms"] = list(platforms)
        data.setdefault(section, []).append(entry)
    with open(p, "w", encoding="utf-8") as f:
        f.write(safe_dump(data, allow_unicode=True, sort_keys=False, width=120))
    return p


# --- реальный dispatch: каждая запись файла вызывает нужную функцию
calls = []


def spy(name, label):
    def wrapper(*a, **kw):
        calls.append(label)
        return ["[OK] " + label]
    return wrapper


# подменяем поведение фрагментов
orig = {}
for fname, label in (
    ("_check_unica_plugin_row", "plugin"),
    ("_check_unica_runtime_row", "runtime-cache"),
    ("_check_unica_v8project_row", "v8project"),
    ("_skill_check", "skill"),
    ("_check_self_skill", "self"),
    ("_runtime_python_slice", "py"),
    ("_pinned_probe_slice", "pinned"),
    ("check_word_com", "word"),
    ("check_libreoffice", "libre"),
    ("check_powershell", "ps"),
    ("check_wscript", "wscript"),
):
    orig[fname] = getattr(preflight, fname)
    setattr(preflight, fname, spy(fname, label))

# для _runtime_python_slice/_pinned_probe_slice вернём py, чтобы ctx не ломался
def py_spy(*a, **kw):
    calls.append("py")
    return "fake-python"
setattr(preflight, "_runtime_python_slice", py_spy)

ready = mk_ready([
    ("unica", "unica MCP plugin", True),
    ("unica", "unica runtime (unica.exe)", True),
    ("unica", "v8project.yaml (work folder)", True),
    ("skills", "grilling", True),
    ("skills", "tz-1c-style", True),
    ("skills", "tz-rezultat-hz", True),
    ("runtime", "tz-rezultat-hz bootstrap (python runtime)", True),
    ("runtime", "pinned packages: python-docx, PyYAML, PyMuPDF, lxml, pywin32", True),
    ("rendering", "word COM", True),
    ("rendering", "libreoffice", True),
    ("tools", "powershell", True),
    ("tools", "wscript", True),
])
out = " ".join(preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE))
run("dispatch-order", calls == ["plugin", "runtime-cache", "v8project", "skill",
                                "self", "py", "pinned", "word", "libre", "ps", "wscript"])
run("no-skip-line", "[SKIP]" not in out)

for fname, fv in orig.items():
    setattr(preflight, fname, fv)
setattr(preflight, "_runtime_python_slice", orig["_runtime_python_slice"])

# --- disabled-запись: пропуск только её фрагмента, остальные выполняются
calls_plugin, calls_runtime = [], []
def spy_plugin(*a, **kw):
    calls_plugin.append(a[0] if a else None)
    return ["[OK]"]
def spy_runtime(*a, **kw):
    calls_runtime.append(a[0] if a else None)
    return ["[OK]"]

orig["_check_unica_plugin_row"] = getattr(preflight, "_check_unica_plugin_row")
preflight._check_unica_plugin_row = spy_plugin
orig["_check_unica_runtime_row"] = getattr(preflight, "_check_unica_runtime_row")
preflight._check_unica_runtime_row = spy_runtime

ready = mk_ready([("unica", "unica MCP plugin", False),
                  ("unica", "unica runtime (unica.exe)", True)])
preflight.check_deps(TMP, ready_path=ready, template_path=TEMPLATE)
run("disabled-skips-only-own", calls_plugin == [] and len(calls_runtime) == 1)

preflight._check_unica_plugin_row = orig["_check_unica_plugin_row"]
preflight._check_unica_runtime_row = orig["_check_unica_runtime_row"]


# --- W02: Phase A/B invocation — dispatch только текущая фаза
def phase_dispatch(name, work, ctx):
    calls.append(name)
    return ["[OK]"]

calls = []
ready_phase = mk_ready([
    ("unica", "unica MCP plugin", True),
    ("unica", "unica runtime (unica.exe)", True),
    ("unica", "v8project.yaml (work folder)", True),
    ("runtime", "tz-rezultat-hz bootstrap (python runtime)", True),
], name="deps-phase.yaml")
preflight.check_deps(TMP, ready_path=ready_phase, template_path=TEMPLATE,
                      dispatch=phase_dispatch, phase="A")
run("phase-a-dispatch-order",
    calls == ["unica MCP plugin", "unica runtime (unica.exe)",
              "tz-rezultat-hz bootstrap (python runtime)"])

calls = []
preflight.check_deps(TMP, ready_path=ready_phase, template_path=TEMPLATE,
                      dispatch=phase_dispatch, phase="B")
run("phase-b-dispatch-order", calls == ["v8project.yaml (work folder)"])

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
