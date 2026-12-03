# -*- coding: utf-8 -*-
"""Тесты Б10 (CLI): verify standalone, флаги rendermd, cwd-независимость.

5.1 verify_template standalone: spec без density (spec["density"]=None)
не должен падать TypeError/KeyError — валидный отчёт.
5.2 tz_tool rendermd прокидывает --spec/--figs/--set (один вход вместо
прямого вызова render_md.py).
5.3 tz_tool build/verify работают из вложенного cwd при абсолютных путях
(format-agent не привязан к корню рабочей папки).
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
TT = os.path.join(SC, "tz_tool.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _docx(path):
    from docx import Document
    from docx.shared import Emu
    d = Document()
    sec = d.sections[0]
    sec.page_width = Emu(7560000); sec.page_height = Emu(10692000)
    for a in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(sec, a + "_emu" if hasattr(sec, a + "_emu") else a, Emu(900000))
    d.add_paragraph("Приложение к ТЗ ФР.000.00.00.0-00")
    d.save(path)


# общий spec (без density) + шаблон
work = tempfile.mkdtemp(prefix="b10-")
spec_path = os.path.join(work, "spec.json")
tpl = os.path.join(work, "tpl.docx")
spec = {"meta": {"doc_type": "техническое ТЗ"},
        "fonts": {}, "styles": {}, "title_block": [], "sections": [],
        "page": {"width_emu": 7560000, "height_emu": 10692000,
                 "margin_left_emu": 900000, "margin_right_emu": 900000,
                 "margin_top_emu": 900000, "margin_bottom_emu": 900000,
                 "header_distance_emu": 500000, "footer_distance_emu": 500000}}
json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False)

# build из вложенного cwd (5.3)
nested = os.path.join(work, "a", "b")
os.makedirs(nested)
r = subprocess.run([PY, "-I", TT, "build", spec_path, "-o", tpl],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace", cwd=nested)
run("build-from-nested-cwd", r.returncode == 0 and os.path.isfile(tpl))
if r.returncode != 0:
    print(r.stderr[-300:])

# verify standalone без density (5.1)
r = subprocess.run([PY, "-I", os.path.join(SC, "verify_template.py"),
                    spec_path, tpl],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace", cwd=nested)
run("verify-standalone-no-density", r.returncode in (0, 1)
    and "Traceback" not in (r.stderr or "")
    and "ОТЧЁТ" in (r.stdout or ""))
if "Traceback" in (r.stderr or ""):
    print(r.stderr[-300:])

# rendermd с флагами (5.2)
md = os.path.join(work, "diff.md")
open(md, "w", encoding="utf-8").write("# Заголовок\n\nТекст.\n")
out = os.path.join(work, "filled.docx")
r = subprocess.run([PY, "-I", TT, "rendermd", md, "--template", tpl,
                    "-o", out, "--set", "КОД=ФР.Т.00.0-01",
                    "--spec", spec_path],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace", cwd=nested)
run("rendermd-flags", r.returncode == 0 and os.path.isfile(out))
if r.returncode != 0:
    print(r.stderr[-300:])

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
