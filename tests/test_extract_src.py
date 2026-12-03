# -*- coding: utf-8 -*-
"""Тест T5 (план §3): происхождение (src) для ВСЕХ элементов шаблона.

(1) у каждого общего раздела src согласован с in_samples (== len(src));
(2) src действительно указывает на содержащие файлы (верификация против
    DOCX-фикстур: каждый перечисленный образец содержит сигнатуру);
(3) условный раздел (вариация) имеет src через variations.sections_src;
(4) таблицы: шаблонная — src из per_sample, миноритарная —
    source_file/sole_source (T1).
"""
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import extract_spec as E  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


W = tempfile.mkdtemp(prefix="src-")
H = "TZH1"


def _para(text):
    return (f'<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:pPr><w:pStyle w:val="{H}"/></w:pPr><w:r><w:t xml:space="preserve">'
            f"{text}</w:t></w:r></w:p>")


def _tbl(headers, rows):
    cols = "".join('<w:gridCol w:w="2000"/>' for _ in headers)
    hdr = "".join(
        f'<w:tc><w:tcPr/><w:p><w:r><w:t xml:space="preserve">{h}</w:t></w:r></w:p></w:tc>'
        for h in headers)
    body = "".join(
        "<w:tr>" + "".join(
            f'<w:tc><w:tcPr/><w:p><w:r><w:t xml:space="preserve">{c}</w:t></w:r></w:p></w:tc>'
            for c in row) + "</w:tr>" for row in rows)
    return ('<w:tbl xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:tblGrid>{cols}</w:tblGrid><w:tr>{hdr}</w:tr>{body}</w:tbl>')


# f1, f2: «Общий раздел» с таблицей «Код|Наименование»; f3: только
# «Особый раздел»
# f1: «Общий раздел» (с таблицей) + «Редкий раздел» (с миноритарной
# таблицей); f2: только «Общий раздел» с той же таблицей
B1 = (_para("Общий раздел")
      + _tbl(["Код", "Наименование"], [["1", "Пример"]])
      + _para("Редкий раздел")
      + _tbl(["Имя", "Синоним", "Тип"], [["Период", "Период", "Дата"]]))
B2 = (_para("Общий раздел")
      + _tbl(["Код", "Наименование"], [["2", "Пример 2"]]))


DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
       '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
       '<w:body>{b}<w:sectPr/></w:body></w:document>')
STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
          f'<w:style w:type="paragraph" w:styleId="{H}"><w:name w:val="heading 1"/>'
          '<w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style></w:styles>')
NUM = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
       '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>')
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
      '</Types>')
R1 = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
      '</Relationships>')
R2 = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
      '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
      '</Relationships>')


def mkdocx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("_rels/.rels", R1)
        z.writestr("word/_rels/document.xml.rels", R2)
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/numbering.xml", NUM)
        z.writestr("word/document.xml", DOC.format(b=body))


files = [os.path.join(W, n) for n in
         ("Образец_ТЗ_А-V1.docx", "Образец_ТЗ_А-V2.docx")]
mkdocx(files[0], B1)
mkdocx(files[1], B2)
specs = [E.extract_one(f) for f in files]
sp = E.intersect_specs(specs)


def _walk(nodes):
    for n in nodes:
        yield n
        yield from _walk(n.get("children") or [])


secs = {E.norm_title(s["title"]): s for s in _walk(sp.get("sections") or [])}
common = secs.get(E.norm_title("Общий раздел"))
var = (sp.get("variations") or {})
src_map = var.get("sections_src") or {}

run("common-src-present", isinstance(common.get("src"), list)
    and len(common["src"]) == 2)
run("common-src-eq-in-samples",
    common.get("in_samples") == len(common.get("src") or []))
run("common-src-files",
    sorted(os.path.basename(f) for f in files[:2]) == sorted(common["src"]))
run("variation-src-map",
    sorted(src_map.get(E.norm_title("Редкий раздел"), []))
    == [os.path.basename(files[0])])

# верификация: каждый перечисленный источник РЕАЛЬНО содержит элемент
ok_common = True
for f in common.get("src") or []:
    sp1 = E.extract_one(os.path.join(W, f))
    sigs = {}
    for s in sp1["sections"]:
        E._section_sigs(s, sigs)
    ok_common &= E.norm_title("Общий раздел") in sigs
run("src-verifies-against-docx", ok_common)
ok_var = True
for f in src_map.get(E.norm_title("Редкий раздел"), []):
    sp1 = E.extract_one(os.path.join(W, f))
    sigs = {}
    for s in sp1["sections"]:
        E._section_sigs(s, sigs)
    ok_var &= E.norm_title("Редкий раздел") in sigs
run("variation-src-verifies", ok_var)

# таблицы: шаблонная — src совпадает с разделом; миноритарная (f3,
# «Имя|Синоним|Тип») — sole_source + source_file
vt = var.get("tables") or []
sole = [t for t in vt if t.get("sole_source")]
run("var-table-source-file",
    len(sole) == 1 and sole[0].get("source_file") == os.path.basename(files[0]))
run("var-table-src-list",
    sole and sole[0].get("src") == [os.path.basename(files[0])])
tbl = [b for b in common.get("body", []) if b.get("type") == "table"]
run("template-table-src",
    tbl and sorted(tbl[0].get("src") or [])
    == sorted(os.path.basename(f) for f in files[:2]))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
