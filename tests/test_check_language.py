# -*- coding: utf-8 -*-
"""Тест check_language: язык проверки правописания документа (2026-11-25).

Негатив (дефект живого прогона и презентации): в итоговом DOCX язык по
умолчанию — чужой (it-IT, унаследован от образцов Word заказчика;
themeFontLang — en-US), в презентации на тексте стоит lang="en-US", а в
стилях по умолчанию языка нет вовсе. Word/PowerPoint проверяет русский
текст чужим словарём и подчёркивает его красным — правка документа
превращается в мусор из ложных ошибок.

Позитив: `--fix --out` даёт чистый документ (exit 0), правка НЕ на месте;
final_gate ловит чужой язык отдельным блоком.
"""
import os
import subprocess
import sys
import tempfile
import zipfile
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
if not os.path.exists(PY):
    PY = sys.executable
sys.path.insert(0, SCRIPTS)

from docx import Document  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.util import Inches  # noqa: E402
import tz_common  # noqa: E402

CHECK = os.path.join(SCRIPTS, "check_language.py")
FINAL_GATE = os.path.join(SCRIPTS, "final_gate.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def sh(args):
    r = subprocess.run([PY, "-I"] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def all_lang_tags(path):
    """Все языковые теги пакета: {часть: [тег, …]}."""
    out = {}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not n.endswith(".xml"):
                continue
            b = z.read(n).decode("utf-8", "ignore")
            tags = re.findall(r'<w:lang[^>]*/>', b)
            tags += re.findall(r'<(?:a:rPr|a:defRPr|a:endParaRPr)[^>]*lang="[^"]*"[^>]*>', b)
            if tags:
                out[n] = tags
    return out


def foreign_tags(path, lang="ru-RU"):
    bad = []
    for part, tags in all_lang_tags(path).items():
        for t in tags:
            m = re.search(r'w:val="([^"]+)"', t) or re.search(r'lang="([^"]+)"', t)
            if m and m.group(1) != lang:
                bad.append((part, t))
    return bad


def make_docx(path, run_lang=None):
    doc = Document()
    doc.add_paragraph("Текст на русском языке — проверка языка документа.")
    if run_lang:
        rPr = doc.paragraphs[0].runs[0]._r.get_or_add_rPr()
        el = OxmlElement("w:lang")
        el.set(qn("w:val"), run_lang)
        rPr.append(el)
    doc.save(path)
    return path


def make_pptx(path, run_lang=None):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    tb = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1))
    run_ = tb.text_frame.paragraphs[0].add_run()
    run_.text = "Текст на русском языке — проверка языка презентации."
    if run_lang:
        run_._r.get_or_add_rPr().set("lang", run_lang)
    prs.save(path)
    return path


work = tempfile.mkdtemp(prefix="lang-")
docx_bad = make_docx(os.path.join(work, "тз.docx"), run_lang="en-US")
pptx_bad = make_pptx(os.path.join(work, "през.pptx"), run_lang="en-US")

# --- негатив: чужой язык в DOCX -------------------------------------------
rc, out = sh([CHECK, docx_bad])
run("docx-foreign-default-fail", rc == 1 and "ИТОГ" in out)
run("docx-foreign-default-reported",
    "it-IT" in out or "en-US" in out)
run("docx-foreign-run-reported", "en-US" in out)
run("docx-foreign-tags-present", len(foreign_tags(docx_bad)) >= 1)

# --- правка: не на месте ------------------------------------------------
rc, out = sh([CHECK, docx_bad, "--fix"])
run("fix-without-out-refused", rc == 2 and "--out" in out)
rc, out = sh([CHECK, docx_bad, "--fix", "--out", docx_bad])
run("fix-in-place-refused", rc == 2 and "на месте" in out)

# --- позитив: --fix --out ------------------------------------------------
docx_ok = os.path.join(work, "тз_ru.docx")
rc, out = sh([CHECK, docx_bad, "--fix", "--out", docx_ok])
run("docx-fix-ok", rc == 0 and os.path.exists(docx_ok))
run("docx-fix-no-foreign", foreign_tags(docx_ok) == [])
rc, out = sh([CHECK, docx_ok])
run("docx-clean-exit0", rc == 0)
run("docx-fix-source-untouched", len(foreign_tags(docx_bad)) >= 1)

# язык по умолчанию и themeFontLang — русские (иначе правка в Word снова красная)
with zipfile.ZipFile(docx_ok) as z:
    styles = z.read("word/styles.xml").decode("utf-8")
    settings = z.read("word/settings.xml").decode("utf-8")
run("docx-default-lang-ru",
    bool(re.search(r'<w:docDefaults>.*?<w:lang w:val="ru-RU"', styles, re.S)))
run("docx-theme-font-lang-ru",
    bool(re.search(r'<w:themeFontLang w:val="ru-RU"', settings)))

# --- негатив/позитив: презентация ---------------------------------------
rc, out = sh([CHECK, pptx_bad])
run("pptx-foreign-fail", rc == 1 and "en-US" in out)
pptx_ok = os.path.join(work, "през_ru.pptx")
rc, out = sh([CHECK, pptx_bad, "--fix", "--out", pptx_ok])
run("pptx-fix-ok", rc == 0 and os.path.exists(pptx_ok))
run("pptx-fix-no-foreign", foreign_tags(pptx_ok) == [])
rc, out = sh([CHECK, pptx_ok])
run("pptx-clean-exit0", rc == 0)

# --- API конвейера: build/render нормализуют сохранённый документ --------
api_doc = make_docx(os.path.join(work, "api.docx"), run_lang="it-IT")
tz_common.set_language_ru(api_doc)
run("api-set-language-ru", foreign_tags(api_doc) == [])
for script in ("build_from_spec.py", "render_md.py"):
    src = open(os.path.join(SCRIPTS, script), encoding="utf-8").read()
    run(f"{script}-normalizes", "set_language_ru(" in src)

# --- final_gate: блок языка всегда в финальном гейте ---------------------
spec_min = os.path.join(work, "spec.json")
open(spec_min, "w", encoding="utf-8").write(
    '{"meta": {"language": "ru"}, "sections": []}')
rc, out = sh([FINAL_GATE, docx_bad, "--spec", spec_min,
              "--skip", "filled", "lint", "map"])
run("final-gate-language-block", rc == 1 and "ЯЗЫК" in out)
rc, out = sh([FINAL_GATE, docx_ok, "--spec", spec_min,
              "--skip", "filled", "lint", "map"])
run("final-gate-clean-with-ru", rc == 0 and "[ИТОГ final_gate] все блоки чисты" in out)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
