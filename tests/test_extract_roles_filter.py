# -*- coding: utf-8 -*-
"""Тест T2 (аудит Г4): мусор из колонки «Роль» не попадает в spec.roles.

Реальные значения из temp/audit/business (таблица прав):
- «Пока такой роли нет, но она нужна» → variations.notes (мусор)
- «Добавление и изменение выработки сотрудников» → roles (именная группа)
- «рткЧтение…» → roles (1С-роль префикс+CamelCase)
- «Кладовщик склада» → roles
- «Начальник смены, Руководитель производства, Оператор производства»
  → каждая из трёх ролей в roles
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


W = tempfile.mkdtemp(prefix="roles-")
H_STYLE = "TZH1"


def _para(text, style):
    return (f'<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r><w:t xml:space="preserve">'
            f"{text}</w:t></w:r></w:p>")


def _tbl(headers, rows):
    cols = "".join('<w:gridCol w:w="2000"/>' for _ in headers)
    hdr_cells = "".join(
        f'<w:tc><w:tcPr/><w:p><w:r><w:t xml:space="preserve">{h}</w:t></w:r></w:p></w:tc>'
        for h in headers)
    body_rows = "".join(
        "<w:tr>" + "".join(
            f'<w:tc><w:tcPr/><w:p><w:r><w:t xml:space="preserve">{c}</w:t></w:r></w:p></w:tc>'
            for c in row) + "</w:tr>" for row in rows)
    return ('<w:tbl xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:tblGrid>{cols}</w:tblGrid><w:tr>{hdr_cells}</w:tr>{body_rows}</w:tbl>')


ROLES = [
    "Пока такой роли нет, но она нужна",
    "Добавление и изменение выработки сотрудников",
    "рткЧтениеРСДанныхТабельногоУчетаРабочегоВремениСотрудниковТехнические",
    "Кладовщик склада",
    "Начальник смены, Руководитель производства, Оператор производства",
    "Использование обработки Рабочий стол производства (РТК)",
]

BODY = (
    _para("Права и роли", H_STYLE)
    + _tbl(["Действие", "Роль"], [[r, r] for r in ROLES])
)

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
NUMBERING_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'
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
DOC_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
    '</Relationships>'
)

f1 = os.path.join(W, "Образец_ТЗ_Х-V1.docx")
with zipfile.ZipFile(f1, "w") as z:
    z.writestr("[Content_Types].xml", CONTENT_TYPES)
    z.writestr("_rels/.rels", ROOT_RELS)
    z.writestr("word/_rels/document.xml.rels", DOC_RELS)
    z.writestr("word/styles.xml", STYLES_XML)
    z.writestr("word/numbering.xml", NUMBERING_XML)
    z.writestr("word/document.xml", DOC_XML.format(body=BODY))

# два одинаковых образца → таблица мажоритарна, роли из неё объединяются
f2 = os.path.join(W, "Образец_ТЗ_Х-V2.docx")
with zipfile.ZipFile(f2, "w") as z:
    z.writestr("[Content_Types].xml", CONTENT_TYPES)
    z.writestr("_rels/.rels", ROOT_RELS)
    z.writestr("word/_rels/document.xml.rels", DOC_RELS)
    z.writestr("word/styles.xml", STYLES_XML)
    z.writestr("word/numbering.xml", NUMBERING_XML)
    z.writestr("word/document.xml", DOC_XML.format(body=BODY))

spec = extract_spec.intersect_specs([extract_spec.extract_one(f1),
                                     extract_spec.extract_one(f2)])
roles = spec.get("roles") or []
notes = (spec.get("variations") or {}).get("notes") or []

run("garbage-not-in-roles",
    not any("такой роли нет" in r for r in roles))
run("garbage-in-notes",
    any("такой роли нет" in n for n in notes))
run("biz-role-kept",
    any(r == "Добавление и изменение выработки сотрудников" for r in roles))
run("1c-role-kept",
    any(r.startswith("рткЧтение") for r in roles))
run("simple-biz-kept", "Кладовщик склада" in roles)
run("comma-split-roles",
    "Начальник смены" in roles and "Руководитель производства" in roles
    and "Оператор производства" in roles)
run("deverbal-nominal-kept",
    any("Использование обработки Рабочий стол производства" in r for r in roles))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
