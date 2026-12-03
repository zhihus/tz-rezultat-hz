# -*- coding: utf-8 -*-
"""Тест user-message-emphasis (naming-and-emphasis-universal, 2026-11-22).

1) синтетический DOCX с фрагментами italic+цвет → extract находит
   элемент, spec.meta.message_emphasis задана;
2) DOCX без выделений → message_emphasis = null;
3) render: маркер [СООБЩЕНИЕ: …] в draft → run по конвенции;
4) lint: маркер при message_emphasis = null → FAIL.

Негативы первыми. extract через extract_one-путь tz_tool? — проще
прямо через extract_spec: specimen-ветка testable отдельно (метка
user-message-emphasis)."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
sys.path.insert(0, S)

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def make_docx(path, emphasized=True):
    import docx
    d = docx.Document()
    d.add_paragraph("Обычный абзац описания функционала системы.")
    p = d.add_paragraph()
    if emphasized:
        r = p.add_run("Пользователю будет показано сообщение о результате.")
        r.italic = True
        r.font.color.rgb = __import__("docx.shared", fromlist=["RGBColor"]).RGBColor(0x1F, 0x49, 0x7D)
    else:
        p.add_run("Пользователю будет показано сообщение о результате.")
    d.save(path)


def run_extract(sample, spec_path):
    cmd = [sys.executable, "-I", os.path.join(S, "extract_spec.py"), sample,
           "--elements", "user-message-emphasis", "-o", spec_path]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.returncode, (p.stdout or '') + (p.stderr or '')


# 1) негатив/позитив: DOCX с выделением → элемент + конвенция
tmp = tempfile.mkdtemp(prefix="msgemp-")
doc1 = os.path.join(tmp, "sample1.docx")
make_docx(doc1, emphasized=True)
sp = os.path.join(tmp, "spec1.json")
rc, out = run_extract(doc1, sp)
spec1 = {}
if os.path.exists(sp):
    spec1 = json.load(open(sp, encoding="utf-8"))
run("emphasis-extracted",
    rc == 0 and os.path.exists(sp) and "user-message-emphasis" in out)
me1 = (spec1.get("meta") or {}).get("message_emphasis")
run("convention-set", bool(me1) and me1.get("italic") is True)

# 2) DOCX без выделений → null
doc2 = os.path.join(tmp, "sample2.docx")
make_docx(doc2, emphasized=False)
sp2 = os.path.join(tmp, "spec2.json")
rc2, out2s = run_extract(doc2, sp2)
spec2 = {}
if os.path.exists(sp2):
    spec2 = json.load(open(sp2, encoding="utf-8"))
me2 = (spec2.get("meta") or {}).get("message_emphasis")
run("no-emphasis-null", rc2 == 0 and me2 is None)

# 3) render: маркер по конвенции
from docx import Document as PyDocx  # noqa: E402
import render_md  # noqa: E402
draft3 = os.path.join(tmp, "draft3.md")
with open(draft3, "w", encoding="utf-8") as fh:
    fh.write("# Раздел\n\nТекст до.\n\n[СООБЩЕНИЕ: Выполнено успешно]\n\nТекст после.\n")
spec3f = os.path.join(tmp, "spec3.json")
json.dump({"meta": {"message_emphasis": {"italic": True,
                                         "color": "1F497D"}}},
          open(spec3f, "w", encoding="utf-8"))
docx3 = os.path.join(tmp, "out3.docx")
found_emph = False
try:
    doc3 = PyDocx()
    with open(draft3, encoding="utf-8") as fh:
        blocks = render_md.parse_md(fh.read().splitlines())
    render_md.render(doc3, blocks, None, json.load(open(spec3f, encoding="utf-8")))
    doc3.save(docx3)
    d = PyDocx(docx3)
    for para in d.paragraphs:
        for r in para.runs:
            if "Выполнено успешно" in r.text and r.italic:
                found_emph = True
except Exception:
    found_emph = False
run("render-applies-convention", found_emph)

# 4) lint: маркер при null → FAIL
import lint_draft  # noqa: E402
spec4f = os.path.join(tmp, "spec4.json")
json.dump({"meta": {"message_emphasis": None}}, open(spec4f, "w", encoding="utf-8"))
viol = lint_draft.lint(draft3, spec4f, "")
run("lint-marker-without-convention",
    any("СООБЩЕНИЕ" in v for v in viol))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
