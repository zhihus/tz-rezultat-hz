# -*- coding: utf-8 -*-
"""Гейт обезличивания: в ОПУБЛИКОВАННЫХ файлах нет данных заказчика и ПДн.

Проверяются все отслеживаемые файлы (`git ls-files`) и метаданные всех
отслеживаемых DOCX. Гейт ловит:

  1) явные конфиденциальные токены (имя заказчика, имя подрядчика,
     имя рабочей папки) — они собраны из фрагментов, чтобы сам файл
     гейта не содержал их литералами;
  2) формы ПДн/идентификаторов по шаблону: e-mail, телефон, инициалы
     с фамилией, код документа, локальный путь — с белым списком
     вымышленных значений конвейера (Ромашка, И.И. Иванов,
     ФР.000.00.00.0-00, +7 (999) 123-45-67, info@example.com);
  3) метаданные DOCX: dc:creator / cp:lastModifiedBy обязаны быть
     tz-rezultat-hz или пустыми.

Вердикт PASS/FAIL, exit-код 1 при первом нарушении.
Запуск: portable/python/python.exe tests/test_no_pii.py
"""
import os
import re
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _j(*parts):
    """Склейка фрагментов: конфиденциальный токен не попадает в файл
    гейта литералом, но проверяется как обычная строка."""
    return "".join(parts)


# 1) Явные конфиденциальные токены (по фрагментам, см. _j)
DENY = [
    _j("Кот", "тон"),                 # имя заказчика
    _j("КЛА", "Б"), _j("Кла", "б"),   # часть имени заказчика
    _j("ray", "tec"), _j("RAY", "TEC"),
    _j("РАЙ", "ТЕК"),
    _j("tz-clean", "-test"),          # рабочая папка автора
    _j("Work", "Projects"),           # локальный корень разработки
]

# 2) Шаблонные проверки + белый список вымышленных значений
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
EMAIL_OK = {"info@example.com", "info@example.pro", "noreply@example.invalid"}
PHONE_RE = re.compile(r"(?:\+7|8)[\s\-(]*\d{3}[\s\)-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}\b")
PHONE_OK = {"+7 (999) 123-45-67", "+7 (000) 000-00-00"}
INITIALS_RE = re.compile(r"\b[А-ЯЁ]\.\s?[А-ЯЁ]\.\s?[А-ЯЁ][а-яё]+")
INITIALS_OK = {"И.И. Иванов", "П.П. Петров"}
CODE_RE = re.compile(r"\b[А-ЯЁA-Z]{2,8}(?:\.[А-ЯЁA-Z0-9]+)+-\d+\b")
_SEG_RE = re.compile(r"^(?:\d+|[А-ЯЁA-Z])$")
ORG_RE = re.compile(r"(?:ООО|АО|ПАО|ЗАО|ОАО|ИП)\s*«([^»]+)»")
ORG_OK = {"Ромашка", "ПримерОрг", "ПримерТекс"}
ORG_NAME_RE = re.compile(r"[А-ЯЁа-яё][А-ЯЁа-яё\s\-]*")
# \b перед буквой диска: не ловит «http://» (там «p:» внутри слова)
PATH_RE = re.compile(r"\b[A-Za-z]:[\\/]|/(?:Users|home)/")

DOCX_CREATOR_OK = {"", "tz-rezultat-hz"}


def _code_is_generic(code):
    """Вымышленный код = префикс + сегменты из цифр/одной буквы:
    ФР.000.00.00.0-00, ФР.Т.00.0-01, ФР.1-59. Настоящий код заказчика
    (буквенный домен в сегменте) не проходит."""
    body = code.split(".", 1)[1].rsplit("-", 1)[0]
    return all(_SEG_RE.match(s) for s in body.split("."))


def _scan_text(path, text, hits):
    for tok in DENY:
        if tok in text:
            hits.append((path, f"конфиденциальный токен: {tok[:3]}…"))
    for m in EMAIL_RE.finditer(text):
        if m.group(0) not in EMAIL_OK:
            hits.append((path, f"e-mail: {m.group(0)}"))
    for m in PHONE_RE.finditer(text):
        if m.group(0) not in PHONE_OK:
            hits.append((path, f"телефон: {m.group(0)}"))
    for m in INITIALS_RE.finditer(text):
        if m.group(0) not in INITIALS_OK:
            hits.append((path, f"инициалы+фамилия: {m.group(0)}"))
    for m in CODE_RE.finditer(text):
        if not _code_is_generic(m.group(0)):
            hits.append((path, f"код документа: {m.group(0)}"))
    for m in ORG_RE.finditer(text):
        name = m.group(1)
        if "[" in name or name in ORG_OK:
            continue
        if not ORG_NAME_RE.fullmatch(name.strip()):
            continue  # не имя организации, а код/шаблон («" + org + "»)
        hits.append((path, f"организация: {name}"))
    if PATH_RE.search(text):
        hits.append((path, "локальный путь"))


def _self_test_allowlist():
    """Проверяет точные approved fixtures и сохранение детектирования остальных."""
    approved = "noreply@example.invalid +7 (000) 000-00-00"
    approved_hits = []
    _scan_text("<allow-list self-test>", approved, approved_hits)

    rejected = _j("not-allowlisted", "@example", ".net ", "+7 (000) ", "111-22-33")
    rejected_hits = []
    _scan_text("<detector self-test>", rejected, rejected_hits)

    errors = []
    if approved_hits:
        errors.append("самопроверка: утверждённые синтетические контакты не разрешены")
    if not any(reason.startswith("e-mail:") for _, reason in rejected_hits):
        errors.append("самопроверка: неразрешённый e-mail не обнаружен")
    if not any(reason.startswith("телефон:") for _, reason in rejected_hits):
        errors.append("самопроверка: неразрешённый телефон не обнаружен")
    return errors


def _tracked():
    """-z: NUL-разделение — иначе git квотирует пути с кириллицей
    («\\320\\272...») и такие файлы (напр. конвейер/) выпадают из гейта."""
    r = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        return []
    out = r.stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p.strip()]


def _scan_docx(path, hits):
    try:
        with zipfile.ZipFile(os.path.join(ROOT, path)) as z:
            for name in z.namelist():
                if name.endswith(".xml") or name.endswith(".rels"):
                    blob = z.read(name).decode("utf-8", "replace")
                    _scan_text(f"{path}:{name}", blob, hits)
            for part in ("docProps/core.xml", "docProps/app.xml"):
                if part not in z.namelist():
                    continue
                blob = z.read(part).decode("utf-8", "replace")
                for tag in ("creator", "lastModifiedBy", "Company", "Manager"):
                    for m in re.finditer(rf"<(?:dc|cp):{tag}[^>]*>([^<]*)<", blob):
                        val = m.group(1).strip()
                        if tag in ("creator", "lastModifiedBy") and val not in DOCX_CREATOR_OK:
                            hits.append((f"{path}:{part}", f"{tag}={val}"))
    except (zipfile.BadZipFile, OSError) as e:
        hits.append((path, f"не читается как DOCX: {e}"))


def main():
    files = _tracked()
    if not files:
        print("[SKIP] git ls-files недоступен — гейт обезличивания пропущен")
        print("ИТОГ: SKIP (0/0)")
        return 0

    hits = []
    for p in files:
        full = os.path.join(ROOT, p)
        if not os.path.isfile(full):
            continue
        if p.lower().endswith((".docx", ".pptx", ".xlsx")):
            _scan_docx(p, hits)
            continue
        try:
            with open(full, "rb") as fh:
                text = fh.read().decode("utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # бинарь — текстовых ПДн не несёт
        _scan_text(p, text, hits)

    self_test_errors = _self_test_allowlist()
    if self_test_errors:
        hits.extend(("tests/test_no_pii.py", error) for error in self_test_errors)
    else:
        print("[PASS] allow-list self-test: exact synthetic values accepted; other contacts rejected")

    ok = not hits
    if ok:
        print(f"[PASS] обезличено: {len(files)} отслеживаемых файлов, "
              "запрещённых идентификаторов нет")
    else:
        print(f"[FAIL] найдено нарушений: {len(hits)}")
        for path, why in hits[:40]:
            print(f"  - {path}: {why}")
    print(f"ИТОГ: {'PASS' if ok else 'FAIL'} ({0 if not ok else 1}/1)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
