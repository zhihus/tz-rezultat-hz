# -*- coding: utf-8 -*-
"""Тест T1 (аудит Г1): миноритарные таблицы из 1 образца НЕ теряются.

Негатив: 0 контентных таблиц вне пересечения → variations.tables пуст.
Позитив: таблица в 1 из 2 образцов → variations.tables непуст, запись
с sole_source: true и source_file (имя образца).
DOCX-фикстуры собираются на месте (минимальные: заголовок + таблица).
"""
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import extract_spec  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


W = tempfile.mkdtemp(prefix="sole-tbl-")
H_STYLE = "TZH1"


def _para(text, style):
    return (f'<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r><w:t xml:space="preserve">'
            f"{text}</w:t></w:r></w:p>")


def _tbl(headers, rows):
    cols = "".join(
        f'<w:gridCol w:w="2000"/>' for _ in headers)
    hdr_cells = "".join(
        f'<w:tc><w:tcPr/><w:p><w:r><w:t xml:space="preserve">{h}</w:t></w:r></w:p></w:tc>'
        for h in headers)
    body_rows = "".join(
        "<w:tr>" + "".join(
            f'<w:tc><w:tcPr/><w:p><w:r><w:t xml:space="preserve">{c}</w:t></w:r></w:p></w:tc>'
            for c in row) + "</w:tr>" for row in rows)
    return ('<w:tbl xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:tblGrid>{cols}</w:tblGrid><w:tr>{hdr_cells}</w:tr>{body_rows}</w:tbl>')


BODY = (
    _para("Источник для разработки", H_STYLE)
    + _tbl(["Реквизит", "Синоним", "Тип"],
           [["Период", "Период", "Дата"], ["Сотрудник", "Сотрудник", "СправочникСсылка.ФизическиеЛица"]])
    + _para("Источники информации", H_STYLE)
    + _tbl(["Показатель", "Значение"], [["Выработка", "120"]])
)
BODY_B = _para("Источник для разработки", H_STYLE)  # без таблиц

DOC_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    '<w:body>{body}<w:sectPr/></w:body></w:document>'
)
STYLES_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    f'<w:style w:type="paragraph" w:styleId="{H_STYLE}"><w:name w:val="heading 1"/>'
    '<w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style></w:styles>'
)
CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
    '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
    '</Types>'
)
ROOT_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '</Relationships>'
)
NUMBERING_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'
)
DOC_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
    '</Relationships>'
)


def make_docx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
        z.writestr("word/styles.xml", STYLES_XML)
        z.writestr("word/numbering.xml", NUMBERING_XML)
        z.writestr("word/document.xml", DOC_XML.format(body=body))


f1 = os.path.join(W, "Образец_ТЗ_Х-V1.docx")
f2 = os.path.join(W, "Образец_ТЗ_Х-V2.docx")
make_docx(f1, BODY)   # обе таблицы только здесь
make_docx(f2, BODY_B)  # раздел общий, таблиц нет

specs = []
for f in (f1, f2):
    specs.append(extract_spec.extract_one(f))

common = extract_spec.intersect_specs(specs)
vt = (common.get("variations") or {}).get("tables") or []

# «Реквизит|Синоним|Тип» — внутри ОБЩЕГО раздела → идёт в тело секции
# (build-тест ниже), в variations НЕ дублируется; «Показатель|Значение»
# — внутри необщего раздела → variations.tables
run("sole-table-present", len(vt) == 1)
run("sole-source-flag",
    any(t.get("sole_source") for t in vt))
run("source-file-recorded",
    any(os.path.basename(f1) == t.get("source_file") for t in vt))
run("in-samples-1", all(t.get("in_samples") == 1 for t in vt))

# НЕГАТИВ: обе таблицы в обоих образцах → мажоритарные, variations пуст
f3 = os.path.join(W, "Образец_ТЗ_Х-V3.docx")
make_docx(f3, BODY)
f4 = os.path.join(W, "Образец_ТЗ_Х-V4.docx")
make_docx(f4, BODY)
specs2 = []
for f in (f3, f4):
    specs2.append(extract_spec.extract_one(f))
common2 = extract_spec.intersect_specs(specs2)
vt2 = (common2.get("variations") or {}).get("tables") or []
run("majority-not-duplicated", len(vt2) == 0)


# --- Т1 (build): миноритарная таблица ВНУТРИ общего раздела попадает
# в тело шаблонной секции (сейчас теряется молча — г1 аудита)
f5 = os.path.join(W, "Образец_ТЗ_Х-V5.docx")
f6 = os.path.join(W, "Образец_ТЗ_Х-V6.docx")
make_docx(f5, BODY)
make_docx(f6, BODY_B)
specs3 = [extract_spec.extract_one(f) for f in (f5, f6)]
common3 = extract_spec.intersect_specs(specs3)
common_secs = common3.get("sections") or []


def _walk_tables(nodes):
    for n in nodes:
        for b in n.get("body", []):
            if b.get("type") == "table":
                yield b
        yield from _walk_tables(n.get("children") or [])

sec_tbls = list(_walk_tables(common_secs))
run("minority-table-in-template",
    any(b.get("sole_source") for b in sec_tbls))
run("minority-source-file",
    any(os.path.basename(f5) == b.get("source_file") for b in sec_tbls))
run("minority-example-row",
    any(b.get("example_row") for b in sec_tbls))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
