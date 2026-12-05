# -*- coding: utf-8 -*-
"""PF-07: контракт кодов возврата find_config.py (W07, ассоциация).

0 — ассоциация найдена/зарегистрирована;
1 — PyYAML отсутствует (не тестируется: portable всегда его имеет);
2 — входной путь / рабочая папка невалидны или не читаемы;
3 — нет однозначной ассоциации (нужен явный выбор) или манифеста нет;
4 — внутренняя ошибка / нечитаемый манифест.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "find_config.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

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


# --- 2: путь не существует / не папка / недоступная рабочая папка ----------
missing = os.path.join(tempfile.gettempdir(), "pf-no-such-dir-xyz123")
r = invoke("--path", missing)
run("missing-path-exit-2", r.returncode == 2)
run("missing-path-report", "папка не существует" in (r.stdout or ""))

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
    run("no-hits-report", "связка 1С не найдена" in (r.stdout or ""))

# --- 3: манифеста нет / пустой ---------------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    r = invoke("--path", td, "--work", td)
    run("no-manifest-exit-3", r.returncode == 3)
    run("no-manifest-report", "манифеста projects.yaml нет" in (r.stdout or ""))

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

# --- 3: неоднозначная находка (несколько cf) --------------------------------
with tempfile.TemporaryDirectory() as td:
    for name in ("a", "b"):
        cf = os.path.join(td, name, "cf")
        os.makedirs(cf)
        open(os.path.join(cf, "Configuration.xml"), "w").write("<x/>")
    write_manifest(td, "projects:\n- name: Тест\n")
    r = invoke("--path", td, "--work", td)
    run("multi-cf-exit-3", r.returncode == 3)
    run("multi-cf-report", "несколько каталогов cf" in (r.stdout or ""))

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

# --- 3: неизвестное имя в --name --------------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    write_manifest(td, "projects:\n- name: А\n- name: Б\n")
    r = invoke("--path", td, "--work", td, "--name", "Гость")
    run("unknown-name-exit-3", r.returncode == 3)
    run("unknown-name-report", "не найден" in (r.stdout or ""))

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

# --- 3: нет --work ----------------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    make_config_hit(td)
    r = invoke("--path", td)
    run("missing-work-exit-3", r.returncode == 3)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
