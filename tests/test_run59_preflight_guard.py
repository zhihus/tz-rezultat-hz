# -*- coding: utf-8 -*-
"""Тест run-59 (Часть E): preflight path guard (cf/cfe).

По spec pipeline-scripts: «Preflight MUST resolve the cf/cfe paths to
absolute, check their existence, and print the ready-to-copy lines
«--config ext=... --config main=...»; a missing path MUST produce an
explicit FAIL before the gates.»

Сценарии:
1) guard-valid-config-lines: v8project.yaml с существующими cf/cfe
   (относительные пути) → строка «--config ext=<abs> --config main=<abs>»,
   без FAIL; пути — абсолютные.
2) guard-missing-fail: v8project.yaml с несуществующим путём → явный FAIL.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
sys.path.insert(0, SCRIPTS)

import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _yaml(main, cfe):
    lines = ["workPath: 'build'", "format: DESIGNER", "source-set:"]
    lines += ["  - name: main", "    type: CONFIGURATION",
              "    path: '%s'" % main]
    lines += ["  - name: cfe", "    type: EXTENSION",
              "    path: '%s'" % cfe]
    return "\n".join(lines) + "\n"


# ── 1) валидные пути → готовая строка --config ──────────────────────────
work = tempfile.mkdtemp(prefix="run59_guard_ok_")
os.makedirs(os.path.join(work, "cf"))
os.makedirs(os.path.join(work, "cfe"))
_write(os.path.join(work, "v8project.yaml"), _yaml("cf", "cfe"))
lines = preflight._check_unica_v8project(work)
text = "\n".join(lines)
run("guard-no-fail", not any("[FAIL" in ln for ln in lines))
run("guard-config-line",
    any("--config ext=" in ln and "--config main=" in ln for ln in lines))
config_line = next((ln for ln in lines
                    if "--config ext=" in ln and "--config main=" in ln), "")
try:
    ext_path, main_path = config_line.split("--config ext=", 1)[1].split(
        " --config main=", 1)
    abs_paths_match = (
        os.path.isabs(ext_path.strip())
        and os.path.isabs(main_path.strip())
        and os.path.samefile(ext_path.strip(), os.path.join(work, "cfe"))
        and os.path.samefile(main_path.strip(), os.path.join(work, "cf"))
    )
except (OSError, ValueError, IndexError):
    abs_paths_match = False
run("guard-abs-paths", abs_paths_match)


# ── 2) отсутствующий путь → явный FAIL ──────────────────────────────────
work2 = tempfile.mkdtemp(prefix="run59_guard_bad_")
_write(os.path.join(work2, "v8project.yaml"), _yaml("no-such-cf", "no-such-cfe"))
lines2 = preflight._check_unica_v8project(work2)
run("guard-missing-fail", any("[FAIL" in ln for ln in lines2))
run("guard-missing-named",
    any("no-such-cf" in ln or "no-such-cfe" in ln for ln in lines2))


fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)