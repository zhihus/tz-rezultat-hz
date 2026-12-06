# -*- coding: utf-8 -*-
"""Тесты check_projects (preflight): манифест — расширенная схема.

Позитив: имя+связка+ответы (doc_type, pii_mode, sample_types) печатаются
с «НЕ переспрашивать»; мёртвый путь связки → WARN «переспросить ОДИН раз»;
неизвестные ключи → WARN (схема поплыла).
Негативы: нет манифеста / пуст / битый YAML / несколько проектов.
"""
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def manifest(work, text):
    io.open(os.path.join(work, "projects.yaml"), "w", encoding="utf-8").write(text)


def run_check(work):
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        preflight.check_projects(work)
    return buf.getvalue()


# позитив: find_config зарегистрировал ассоциацию → check_projects OK
tmp = tempfile.mkdtemp(prefix="cp-fc-")
cf_dir = os.path.join(tmp, "cf")
os.makedirs(cf_dir)
open(os.path.join(cf_dir, "Configuration.xml"), "w").write("<x/>")
manifest(tmp, "projects:\n- name: Тест\n")
import subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "find_config.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
r = subprocess.run([PY, "-I", FC, "--path", tmp, "--work", tmp],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
run("find-config-registered", r.returncode == 0
    and not os.path.exists(os.path.join(tmp, "v8project.yaml")))
out = run_check(tmp)
run("config-alive-after-association", "[OK  ] связка 1С" in out)

# позитив: полная запись
tmp = tempfile.mkdtemp(prefix="cp-full-")
d = os.path.join(tmp, "cf")
os.makedirs(d)
manifest(tmp, """projects:
- name: Тест
  customer: Заказчик
  created: 2026-11-18
  config:
    main: %s
    ext:
  doc_type: техническое-ТЗ
  pii_mode: sanitize
  sample_types: [бизнес-ТЗ, техническое-ТЗ]
""" % d.replace("\\", "/"))
out = run_check(tmp)
run("answers-not-reasked", "doc_type=техническое-ТЗ" in out and "pii_mode=sanitize" in out
    and "НЕ переспрашивать" in out)
run("sample-types-printed", "sample_types" in out)
run("config-alive-ok", "[OK  ] связка 1С" in out)

# позитив: мёртвый путь связки
tmp = tempfile.mkdtemp(prefix="cp-dead-")
manifest(tmp, """projects:
- name: Тест
  config:
    main: %s/нет-такой-папки
""" % tmp.replace("\\", "/"))
out = run_check(tmp)
run("dead-config-warn-reask-once", "WARN" in out and "переспросить ОДИН раз" in out)

# негативы + неизвестный ключ
tmp = tempfile.mkdtemp(prefix="cp-empty-")
run("no-manifest-warn", "WARN" in run_check(tmp))

tmp = tempfile.mkdtemp(prefix="cp-bad-")
manifest(tmp, "projects: [брeak\n  bad yaml: [")
# PF-13: битый YAML — критическая ошибка конфигурации → [FAIL]
run("broken-yaml-fail", "FAIL" in run_check(tmp) and "не читается" in run_check(tmp))

tmp = tempfile.mkdtemp(prefix="cp-clutter-")
manifest(tmp, """projects:
- name: Тест
  client: Ромашка
  date: 2026-11-16
""")
out = run_check(tmp)
run("unknown-keys-warn", "WARN" in out and ("client" in out or "неизвестн" in out))

tmp = tempfile.mkdtemp(prefix="cp-multi-")
manifest(tmp, """projects:
- name: А
- name: Б
""")
run("multi-projects-ok", "несколько" in run_check(tmp))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
