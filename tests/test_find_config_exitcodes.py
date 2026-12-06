# -*- coding: utf-8 -*-
"""PF-07: контракт кодов возврата find_config.py (W07, ассоциация).

0 — ассоциация найдена/зарегистрирована;
1 — PyYAML отсутствует (не тестируется: portable всегда его имеет);
2 — входной путь / рабочая папка невалидны или не читаемы;
3 — нет однозначной ассоциации (нужен явный выбор) или манифеста нет;
4 — внутренняя ошибка / нечитаемый манифест.
"""
import builtins
import contextlib
import io
import os
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "find_config.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
SCRIPTS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import find_config as find_config_module  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def invoke(*args):
    return subprocess.run([PY, "-I", FC] + list(args),
                          capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def write_manifest(work, text):
    with open(os.path.join(work, "projects.yaml"), "w",
                  encoding="utf-8") as f:
        f.write(text)


def make_config_hit(work):
    cf = os.path.join(work, "cf")
    os.makedirs(cf)
    open(os.path.join(cf, "Configuration.xml"), "w").write("<x/>")
    return cf


# --- 1: обязательный PyYAML отсутствует ------------------------------------
_original_import = builtins.__import__


def _import_without_yaml(name, *args, **kwargs):
    if name == "yaml":
        raise ImportError("simulated missing PyYAML")
    return _original_import(name, *args, **kwargs)


_missing_yaml_code = None
with mock.patch("builtins.__import__", side_effect=_import_without_yaml):
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            find_config_module._require_yaml("test")
        except SystemExit as exc:
            _missing_yaml_code = exc.code
run("missing-pyyaml-exit-1", _missing_yaml_code == 1)


# --- 2: путь не существует / не папка / недоступная рабочая папка ----------
missing = os.path.join(tempfile.gettempdir(), "pf-no-such-dir-xyz123")
r = invoke("--path", missing)
run("missing-path-exit-2", r.returncode == 2)
run("missing-path-report", "папка конфигурации не существует" in (r.stdout or ""))

with tempfile.TemporaryDirectory() as td:
    afile = os.path.join(td, "a-file.txt")
    open(afile, "w").write("x")
    r = invoke("--path", afile)
    run("file-path-exit-2", r.returncode == 2)

with tempfile.TemporaryDirectory() as td:
    r = invoke("--path", td, "--work", os.path.join(td, "nope"))
    run("bad-work-exit-2", r.returncode == 2)

# --- 3: путь валиден, но связки нет ----------------------------------------
with tempfile.TemporaryDirectory() as td:
    r = invoke("--path", td, "--work", td)
    run("no-hits-exit-3", r.returncode == 3)
    run("no-hits-report", "признаки конфигурации 1С не найдены" in (r.stdout or ""))
    run("no-hits-warn", "[WARN] ассоциация конфигурации и проекта не определена" in (r.stdout or ""))
    run("no-hits-pauses-project", "Подготовка проекта приостановлена" in (r.stdout or ""))
    run("no-hits-blocking-message", "Работа остановлена." in (r.stdout or ""))

# --- 3: манифеста нет / пустой ---------------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    r = invoke("--path", td, "--work", td)
    run("no-manifest-exit-3", r.returncode == 3)
    run("no-manifest-report", "манифест projects.yaml отсутствует" in (r.stdout or ""))

with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects: []\n")
    r = invoke("--path", td, "--work", td)
    run("empty-projects-exit-3", r.returncode == 3)

# --- 4: битый манифест ------------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects: [брeak\n  bad yaml: [")
    r = invoke("--path", td, "--work", td)
    run("corrupt-manifest-exit-4", r.returncode == 4)

with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects: {не-список}\n")
    r = invoke("--path", td, "--work", td)
    run("nonlist-projects-exit-4", r.returncode == 4)

# --- 3: отдельные файлы .cf/.cfe классифицируются по расширению -------------
with tempfile.TemporaryDirectory() as td:
    main_dir = os.path.join(td, "main-files")
    ext_dir = os.path.join(td, "extension-files")
    os.makedirs(main_dir)
    os.makedirs(ext_dir)
    open(os.path.join(main_dir, "Accounting.cf"), "wb").write(b"main")
    open(os.path.join(ext_dir, "Patch.cfe"), "wb").write(b"extension")
    write_manifest(td, "projects:\n- name: Файловая конфигурация\n")
    r = invoke("--path", td, "--work", td)
    run("cf-cfe-files-exit-0", r.returncode == 0)
    import yaml
    saved = yaml.safe_load(open(os.path.join(td, "projects.yaml"), encoding="utf-8"))
    cfg = saved["projects"][0]["config"]
    run("cf-file-main-directory", cfg.get("main") == os.path.abspath(main_dir))
    run("cfe-file-extension-directory", cfg.get("ext") == os.path.abspath(ext_dir))


# --- 3: неоднозначная находка (несколько cf) --------------------------------
with tempfile.TemporaryDirectory() as td:
    for name in ("a", "b"):
        cf = os.path.join(td, name, "cf")
        os.makedirs(cf)
        open(os.path.join(cf, "Configuration.xml"), "w").write("<x/>")
    write_manifest(td, "projects:\n- name: Тест\n")
    r = invoke("--path", td, "--work", td)
    run("multi-cf-exit-3", r.returncode == 3)
    run("multi-cf-report", "несколько каталогов основной конфигурации" in (r.stdout or ""))

# --- 2: ошибка обхода каталогов не маскируется как частичный успех ----------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects:\n- name: Тест\n")
    before = open(os.path.join(td, "projects.yaml"), encoding="utf-8").read()

    def _walk_with_permission_error(path, onerror=None):
        if onerror:
            onerror(PermissionError("simulated denied directory"))
        return iter(())

    code = None
    output = io.StringIO()
    with mock.patch.object(find_config_module.os, "walk", side_effect=_walk_with_permission_error):
        with contextlib.redirect_stdout(output):
            try:
                find_config_module._main_impl(SimpleNamespace(
                    path=td, work=td, max_depth=4, name=None))
            except SystemExit as exc:
                code = exc.code
    run("walk-error-exit-2", code == 2)
    run("walk-error-blocking-message", "Работа остановлена." in output.getvalue())
    after = open(os.path.join(td, "projects.yaml"), encoding="utf-8").read()
    run("walk-error-no-manifest-write", before == after)


# --- 3: несколько проектов без --name ---------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects:\n- name: А\n- name: Б\n")
    r = invoke("--path", td, "--work", td)
    run("multi-projects-exit-3", r.returncode == 3)
    run("multi-projects-report", "несколько проектов" in (r.stdout or "")
        and "#1" in (r.stdout or ""))
    # манифест не тронут
    import yaml
    data = yaml.safe_load(open(os.path.join(td, "projects.yaml"),
                                  encoding="utf-8"))
    run("multi-projects-no-write", data == {"projects": [{"name": "А"},
                                                       {"name": "Б"}]})

# --- 4: невалидная запись не отбрасывается среди корректных -----------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    original = "projects:\n- name: Корректный\n- сломанная-запись\n"
    write_manifest(td, original)
    r = invoke("--path", td, "--work", td)
    run("invalid-project-record-exit-4", r.returncode == 4)
    run("invalid-project-record-no-write",
        open(os.path.join(td, "projects.yaml"), encoding="utf-8").read() == original)


# --- 3: неизвестное имя в --name --------------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects:\n- name: А\n- name: Б\n")
    r = invoke("--path", td, "--work", td, "--name", "Гость")
    run("unknown-name-exit-3", r.returncode == 3)
    run("unknown-name-report", "не найден" in (r.stdout or ""))

# --- 3: повторяющееся имя нельзя разрешить выбором первого -----------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    original = "projects:\n- name: Дубликат\n- name: Дубликат\n"
    write_manifest(td, original)
    r = invoke("--path", td, "--work", td, "--name", "Дубликат")
    run("duplicate-name-exit-3", r.returncode == 3)
    run("duplicate-name-no-write",
        open(os.path.join(td, "projects.yaml"), encoding="utf-8").read() == original)


# --- 0: явный --name выбирает и регистрирует --------------------------------
with tempfile.TemporaryDirectory() as td:
    cf = make_config_hit(td)
    write_manifest(td, "projects:\n"
                         "- name: А\n"
                         "  config:\n"
                         "    main: '%s'\n"
                         "- name: Б\n"
                         "  customer: Заказчик\n" % "x/y")
    r = invoke("--path", td, "--work", td, "--name", "Б")
    run("explicit-name-exit-0", r.returncode == 0)
    import yaml
    data = yaml.safe_load(open(os.path.join(td, "projects.yaml"),
                                  encoding="utf-8"))
    b = next(p for p in data["projects"] if p.get("name") == "Б")
    run("explicit-name-registered", b.get("config", {}).get("main") == os.path.abspath(cf))
    a = next(p for p in data["projects"] if p.get("name") == "А")
    run("explicit-name-other-untouched", a.get("config", {}).get("main") == "x/y")
    run("explicit-name-other-data-kept", b.get("customer") == "Заказчик")

# --- 0: регистрируется + идемпотентность + сохранение данных ----------------
with tempfile.TemporaryDirectory() as td:
    cf = make_config_hit(td)
    manifest_text = """projects:
- name: Тест
  customer: Заказчик
  created: 2026-11-18
  doc_type: техническое-ТЗ
  pii_mode: sanitize
  sample_types: [бизнес-ТЗ, техническое-ТЗ]
  custom_field: сохранить-этот-ключ
"""
    write_manifest(td, manifest_text)
    r1 = invoke("--path", td, "--work", td)
    run("single-project-exit-0", r1.returncode == 0)
    run("single-project-report", "связка зарегистрирована" in (r1.stdout or ""))

    import yaml
    data = yaml.safe_load(open(os.path.join(td, "projects.yaml"),
                                  encoding="utf-8"))
    entry = data["projects"][0]
    run("registry-main-filled", entry.get("config", {}).get("main") == os.path.abspath(cf))
    run("registry-preserves-name", entry.get("name") == "Тест")
    run("registry-preserves-customer", entry.get("customer") == "Заказчик")
    run("registry-preserves-created", str(entry.get("created")) == "2026-11-18")
    run("registry-preserves-doc-type", entry.get("doc_type") == "техническое-ТЗ")
    run("registry-preserves-pii", entry.get("pii_mode") == "sanitize")
    run("registry-preserves-sample-types", entry.get("sample_types") == ["бизнес-ТЗ", "техническое-ТЗ"])
    run("registry-preserves-custom-key", entry.get("custom_field") == "сохранить-этот-ключ")

    content1 = open(os.path.join(td, "projects.yaml"), encoding="utf-8").read()
    r2 = invoke("--path", td, "--work", td)
    run("second-run-exit-0", r2.returncode == 0)
    run("second-run-idempotent-report", "уже актуальна" in (r2.stdout or ""))
    content2 = open(os.path.join(td, "projects.yaml"), encoding="utf-8").read()
    run("second-run-no-write", content1 == content2)

    # v8project.yaml не создаётся
    run("no-v8project-created", not os.path.exists(os.path.join(td, "v8project.yaml")))

    # exit 42 нигде
    for code in (r1.returncode, r2.returncode):
        if code == 42:
            run("never-exit-42", False)
            break
    else:
        run("never-exit-42", True)

# --- 2: нет --work — неверный входной контекст ------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    r = invoke("--path", td)
    run("missing-work-exit-2", r.returncode == 2)
    run("missing-work-blocks", "Работа остановлена." in (r.stdout or ""))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
