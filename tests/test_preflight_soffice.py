# -*- coding: utf-8 -*-
"""Тест machine-independent поиска LibreOffice в preflight.

Негатив (до фикса): _soffice_candidates только env + PATH + portable/,
пути scoop/Program Files не находит.
Позитив: scoop-путь и Program Files-путь находятся; несуществующие
кандидаты пропускаются; env TZ_SOFFICE — первый кандидат.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="soffice-")

# сначала env — всегда первый
os.environ["TZ_SOFFICE"] = os.path.join(work, "x.exe")
cands = preflight._soffice_candidates(env="TZ_SOFFICE", home=work)
run("env-first", cands and cands[0] == os.path.join(work, "x.exe"))

# scoop-путь
scoop = os.path.join(work, "scoop", "apps", "libreoffice", "26.8.3",
                     "LibreOffice", "program", "soffice.exe")
os.makedirs(os.path.dirname(scoop))
open(scoop, "w").write("x")
cands = preflight._soffice_candidates(env="", home=work)
run("scoop-found", any(c == scoop for c in cands))

# Program Files
pf = os.path.join(work, "pf", "LibreOffice", "program", "soffice.exe")
os.makedirs(os.path.dirname(pf))
open(pf, "w").write("x")
cands = preflight._soffice_candidates(env="", home=work,
                                       program_files=os.path.join(work, "pf"),
                                       program_files_x86=os.path.join(work, "pf_x86"))
run("program-files-found", pf in cands)

# несуществующие кандидаты пропускаются
cands = preflight._soffice_candidates(env="", home=work)
def ok_cand(c):
    return c == "soffice" or os.path.exists(c)
run("nonexistent-skipped", all(ok_cand(c) for c in cands))

# portable — как раньше
port = os.path.join(work, "portable", "libreoffice", "program", "soffice.exe")
os.makedirs(os.path.dirname(port))
open(port, "w").write("x")
cands = preflight._soffice_candidates(env="", home=work, portable_root=work)
run("portable-found", port in cands)

for k in ("TZ_SOFFICE",):
    os.environ.pop(k, None)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
