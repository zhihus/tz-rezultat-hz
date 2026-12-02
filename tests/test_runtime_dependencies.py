# -*- coding: utf-8 -*-
"""Тесты контракта обязательных зависимостей рантайма
(change require-pyyaml-runtime-dependency, capability runtime-dependencies).

TEST FIRST: негативы воспроизводят дефект — обязательный импорт `yaml`
не входил ни в пробу валидации кандидата, ни в пробу активного рантайма,
поэтому неполный рантайм признавался исправным.

Проверки НЕ зависят от случайного состава portable/python:
- отсутствие зависимости моделируется (стаб `yaml` → ImportError;
  подмена subprocess.run у bootstrap);
- положительный сценарий — пробным импортом в текущем интерпретаторе.

Запуск: portable/python/python.exe -I tests/test_runtime_dependencies.py
"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL_DIR = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz")
SCRIPTS = os.path.join(SKILL_DIR, "scripts")
INIT_PROJECT = os.path.join(SCRIPTS, "init_project.py")
sys.path.insert(0, SKILL_DIR)
sys.path.insert(0, SCRIPTS)

import bootstrap  # noqa: E402

try:
    import preflight  # noqa: E402
except Exception as e:  # pragma: no cover
    preflight = None
    print("[WARN] preflight не импортируется: %s" % e)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PY = os.path.join(ROOT, "portable", "python", "python.exe")
if not os.path.exists(PY):
    PY = sys.executable

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _mkfunc(rc, out=""):
    class R:
        returncode = rc
        stdout = out
        stderr = ""
    return R()


def _mods_arg(calls):
    """Строка, переданная в `python -c <строка>` среди зафиксированных
    вызовов subprocess.run."""
    for args in calls:
        if len(args) > 2 and args[1] == "-c":
            return args[2]
    return ""


def _fake_python_root():
    """Каталог-«кандидат» с пустым файлом интерпретатора (пробный импорт
    подменяется subprocess.run — реальный python не нужен)."""
    target = bootstrap._target()
    root = tempfile.mkdtemp(prefix="dep-cand-")
    ver_dir = os.path.join(root, bootstrap.PY_DIRNAME)
    py = (bootstrap._py_exe(ver_dir, "win-x64") if target == "win-x64"
          else bootstrap._venv_python(ver_dir))
    os.makedirs(os.path.dirname(py), exist_ok=True)
    open(py, "w").close()
    return root, target


# --- 1. Единый источник обязательных импортов (якорь против регрессии) ----
probe = getattr(bootstrap, "required_imports_probe", None)
run("bootstrap экспортирует required_imports_probe", callable(probe))

probe_linux = probe("linux-x64") if callable(probe) else ""
probe_win = probe("win-x64") if callable(probe) else ""
run("проба импортов (linux) содержит yaml", "yaml" in probe_linux)
run("проба импортов (win) содержит yaml", "yaml" in probe_win)
run("проба импортов (win) содержит win32com.client",
    "win32com.client" in probe_win)
run("проба импортов (linux) без win32com.client",
    "win32com.client" not in probe_linux)
run("проба импортов (win) содержит pythoncom", "pythoncom" in probe_win)
run("проба импортов (linux) без pythoncom", "pythoncom" not in probe_linux)

# --- 1b. Позитив: проба проходит в текущем (dev) интерпретаторе ----------
if callable(probe):
    r = subprocess.run([PY, "-c", probe(bootstrap._target())],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    run("проба импортов проходит в полном интерпретаторе",
        r.returncode == 0)

# --- 2. Валидация кандидата проверяет yaml до активации -------------------
root, target = _fake_python_root()
calls = []


def fake_validate(args, **kw):
    calls.append(list(args))
    if "--version" in args:
        return _mkfunc(0, "Python %s" % bootstrap.PY_VERSION)
    return _mkfunc(1, "ModuleNotFoundError: No module named 'yaml'")  # импорт


with mock.patch.object(bootstrap.subprocess, "run", side_effect=fake_validate):
    ok_v, detail_v = bootstrap.validate_candidate(root, target)
run("validate_candidate: проба включает yaml", "yaml" in _mods_arg(calls))
run("validate_candidate: отсутствие импорта → отказ",
    (not ok_v) and "импорт" in detail_v.lower())

# --- 3. Проверка активного рантайма выявляет отсутствие зависимости -------
calls2 = []


def fake_active(args, **kw):
    calls2.append(list(args))
    if "--version" in args:
        return _mkfunc(0, "Python %s" % bootstrap.PY_VERSION)
    return _mkfunc(1, "ModuleNotFoundError: No module named 'yaml'")


root2, target2 = _fake_python_root()
bootstrap.write_manifest_atomic(root2, {"schema": 1,
                                        "active": {"python": bootstrap.PY_DIRNAME}})
with mock.patch.object(bootstrap.subprocess, "run", side_effect=fake_active):
    ok_a, detail_a = bootstrap.check_active(root2)
run("check_active: проба включает yaml", "yaml" in _mods_arg(calls2))
run("check_active: отсутствие импорта → невалиден",
    (not ok_a) and "импорт" in detail_a.lower())

# --- 4. Preflight: понятная диагностика без traceback ---------------------
if preflight is not None:
    root3, _ = _fake_python_root()
    bootstrap.write_manifest_atomic(root3, {"schema": 1,
                                            "active": {"python": bootstrap.PY_DIRNAME}})

    def fake_pf(args, **kw):
        return _mkfunc(1, "ModuleNotFoundError: No module named 'yaml'")

    buf = io.StringIO()
    with mock.patch.object(bootstrap, "_resolve_root", lambda *a, **k: root3), \
            mock.patch.object(subprocess, "run", side_effect=fake_pf):
        try:
            with contextlib.redirect_stdout(buf):
                preflight.check_runtime()
        except Exception as e:  # traceback наружу — дефект
            buf.write("\nEXC:%s" % e)
    out = buf.getvalue()
    run("preflight: отсутствие зависимости → [FAIL] runtime",
        "[FAIL]" in out and "runtime" in out)
    run("preflight: указывает пересобрать Bootstrap",
        "Bootstrap" in out and "--rebuild" in out)
    run("preflight: без необработанного traceback", "Traceback" not in out)

    # позитив: пробный импорт проходит → [OK] runtime
    buf2 = io.StringIO()
    with mock.patch.object(bootstrap, "_resolve_root", lambda *a, **k: root3), \
            mock.patch.object(subprocess, "run", side_effect=lambda *a, **k: _mkfunc(0, "")):
        with contextlib.redirect_stdout(buf2):
            preflight.check_runtime()
    run("preflight: полный рантайм → [OK] runtime", "[OK" in buf2.getvalue())

# --- 5. init_project: отсутствие PyYAML → ненулевой код --------------------
# portable/python изолирован (_pth) и игнорирует PYTHONPATH, поэтому стаб
# подкладываем внутрь процесса: sys.path.insert(0, stub) + runpy.
stub = tempfile.mkdtemp(prefix="dep-stub-")
with open(os.path.join(stub, "yaml.py"), "w", encoding="utf-8") as f:
    f.write("raise ImportError('simulated: PyYAML отсутствует')\n")

_DRIVER = (
    "import sys, runpy\n"
    "stub, init, work, samples = sys.argv[1:5]\n"
    "sys.path.insert(0, stub)\n"
    "sys.argv = [init, '--work', work, '--name', 'demo',"
    " '--samples', samples]\n"
    "runpy.run_path(init, run_name='__main__')\n"
)

work = tempfile.mkdtemp(prefix="dep-init-")
samples = os.path.join(work, "samples")
os.makedirs(samples, exist_ok=True)
r = subprocess.run([PY, "-c", _DRIVER, stub, INIT_PROJECT, work, samples],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
run("init_project: отсутствие PyYAML → ненулевой код", r.returncode != 0)
run("init_project: сообщение об отсутствии зависимости",
    "pyyaml" in ((r.stdout or "") + (r.stderr or "")).lower())

# позитив: init_project с рабочим yaml завершается успешно
work2 = tempfile.mkdtemp(prefix="dep-init-ok-")
samples2 = os.path.join(work2, "samples")
os.makedirs(samples2, exist_ok=True)
r2 = subprocess.run([PY, INIT_PROJECT, "--work", work2, "--name", "demo",
                     "--samples", samples2],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("init_project: с PyYAML → код 0", r2.returncode == 0)

# --- 6. find_config: отсутствие PyYAML → ненулевой код без traceback ------
FIND_CONFIG = os.path.join(SCRIPTS, "find_config.py")
fc = tempfile.mkdtemp(prefix="dep-fc-")
fc_cfg = os.path.join(fc, "cfg")
os.makedirs(fc_cfg, exist_ok=True)
open(os.path.join(fc_cfg, "My.cf"), "w").close()
fc_work = os.path.join(fc, "work")
os.makedirs(fc_work, exist_ok=True)
with open(os.path.join(fc_work, "projects.yaml"), "w", encoding="utf-8") as f:
    f.write("projects:\n  - name: demo\n    config: {}\n")

_FC_DRIVER = (
    "import sys, runpy\n"
    "stub, script, path, work = sys.argv[1:5]\n"
    "sys.path.insert(0, stub)\n"
    "sys.argv = [script, '--path', path, '--work', work, '--name', 'demo']\n"
    "runpy.run_path(script, run_name='__main__')\n"
)
r = subprocess.run([PY, "-c", _FC_DRIVER, stub, FIND_CONFIG, fc_cfg, fc_work],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
fc_out = (r.stdout or "") + (r.stderr or "")
run("find_config: отсутствие PyYAML → ненулевой код", r.returncode != 0)
run("find_config: понятное сообщение (PyYAML/Bootstrap)",
    "pyyaml" in fc_out.lower() and "Bootstrap" in fc_out)
run("find_config: без необработанного traceback", "Traceback" not in fc_out)

# --- 7. verify_template: отсутствие PyYAML → ненулевой код без traceback ---
VERIFY = os.path.join(SCRIPTS, "verify_template.py")
_VT_DRIVER = (
    "import sys, importlib.util\n"
    "stub, script = sys.argv[1:3]\n"
    "sys.path.insert(0, stub)\n"
    "spec = importlib.util.spec_from_file_location('vt_under_test', script)\n"
    "m = importlib.util.module_from_spec(spec)\n"
    "spec.loader.exec_module(m)\n"
    "m._verify_report_enabled('nonexistent.docx')\n"
    "print('NO_EXIT')\n"
)
r = subprocess.run([PY, "-c", _VT_DRIVER, stub, VERIFY],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
vt_out = (r.stdout or "") + (r.stderr or "")
run("verify_template: отсутствие PyYAML → ненулевой код", r.returncode != 0)
run("verify_template: понятное сообщение", "pyyaml" in vt_out.lower())
run("verify_template: без необработанного traceback", "Traceback" not in vt_out)

# --- 8. Bootstrap main(): провал валидации кандидата → манифест не тронут --
root4 = tempfile.mkdtemp(prefix="dep-main-")
bootstrap.write_manifest_atomic(root4, {"schema": 2,
                                        "active": {"python": bootstrap.PY_DIRNAME}})
before = bootstrap.read_manifest(root4)
writes = []
_argv = sys.argv
try:
    with mock.patch.object(bootstrap, "build_candidate",
                           return_value=(True, "ok")), \
            mock.patch.object(bootstrap, "validate_candidate",
                              return_value=(False, "нет yaml")), \
            mock.patch.object(bootstrap, "write_manifest_atomic",
                              side_effect=lambda *a, **k: writes.append(a)):
        sys.argv = ["bootstrap.py", "--root", root4, "--rebuild", "--no-grilling"]
        code = bootstrap.main()
finally:
    sys.argv = _argv
run("main: провал валидации кандидата → код 1", code == 1)
run("main: write_manifest_atomic не вызван", writes == [])
run("main: manifest не изменён", bootstrap.read_manifest(root4) == before)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
