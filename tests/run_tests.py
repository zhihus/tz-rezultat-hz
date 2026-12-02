# Элементные тесты конвейера: по одному на элемент каталога, встреченный в образцах.
# Запуск: python tests/run_tests.py --all | --random N [--seed S]
# Каждый тест = проверка ОДНОГО элемента в собранном шаблоне против золотого
# эталона (spec + факты образцов). Результат: tests/results/run-<timestamp>.md
import argparse, glob, json, os, random, re, subprocess, sys
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "конвейер"))
SAMPLES = os.path.join(ROOT, "references", "business-tz")

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from docx import Document  # noqa: E402
import extract_spec as E  # noqa: E402


def all_text(doc):
    parts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                parts.append(c.text)
    return "\n".join(parts)


def samples_present():
    """Есть ли образцы для golden-проверок (не считая ~$-файлов)."""
    return bool([f for f in glob.glob(os.path.join(SAMPLES, "*.docx"))
                 if not os.path.basename(f).startswith("~$")])


def require_samples():
    """SKIP (exit 0), если образцов нет: их отсутствие — условие среды,
    не регрессия. Импортёры (test_png_only, test_verify_settings и др.)
    вызывают spec_and_doc(), поэтому guard стоит именно там."""
    if not samples_present():
        print(f"[SKIP] no samples in {SAMPLES}")
        print("ИТОГ: SKIP (0/0)")
        sys.exit(0)


def spec_and_doc():
    """Полный прогон extract→build → (spec, doc, текст шаблона)."""
    require_samples()
    files = [f for f in sorted(glob.glob(os.path.join(SAMPLES, "*.docx")))
             if not os.path.basename(f).startswith("~$")]
    spec = E.intersect_specs([E.extract_one(f) for f in files])
    spec.setdefault("meta", {})["samples_dir"] = SAMPLES
    out = os.path.join(ROOT, "temp", "element-tests")
    os.makedirs(out, exist_ok=True)
    sp_path = os.path.join(out, "spec.json")
    docx_path = os.path.join(out, "шаблон.docx")
    json.dump(spec, open(sp_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "конвейер", "tz_tool.py"),
                        "build", sp_path, "-o", docx_path],
                       cwd=os.path.join(ROOT, "конвейер"), capture_output=True)
    if r.returncode != 0 or not os.path.exists(docx_path):
        err = (r.stdout + r.stderr).decode("utf-8", "replace")[-400:]
        raise RuntimeError("build упал: " + err)
    return spec, Document(docx_path), docx_path


# --- Элементные тесты (id из document-model.ru.yaml) -----------------------

def _norm_ph(s):
    """Нормализация плейсхолдеров: пример может рендериться отдельной
    строкой (документированный компромисс v6) — сравниваем токены."""
    s = re.sub(r"\s*\|\s*пример: [^\]]*", "", s)
    s = re.sub(r"^\[пример: [^\]]*\]$", "", s, flags=re.M)
    s = re.sub(r"\[\s*([^\]]*?)\s*\]", r"[\1]", s)  # пробелы внутри токена
    return re.sub(r"\s+", " ", s)


def t_title_page(spec, doc, text):
    tb = spec.get("title_block") or []
    need = [it["text"] for it in tb if it.get("text")]
    tnorm = _norm_ph(text)
    miss = [t for t in need if _norm_ph(t) not in tnorm]
    return (not miss, f"строк титула из образца: {len(need)}, отсутствуют: {miss[:3]}")


def t_approval_sheet(spec, doc, text):
    ok = "ЗАКАЗЧИК" in text and "ИСПОЛНИТЕЛЬ" in text
    return (ok, "блок подписей ЗАКАЗЧИК/ИСПОЛНИТЕЛЬ на титуле" if ok else "блок подписей не найден")


def t_toc(spec, doc, text):
    toc = spec.get("toc", {})
    ok = toc.get("present", True) and doc.sections[0].footer is not None
    field = any("TOC" in (p._p.xml or "") for p in doc.paragraphs)
    return (field, "TOC-поле присутствует" if field else "TOC-поле отсутствует")


def t_header(spec, doc, text):
    hf = (spec.get("header_footer") or {}).get("header") or {}
    lines = [it.get("text", "") for it in hf.get("paragraphs", []) if it.get("text")]
    if not lines:
        return (True, "header пуст по образцам — проверка не применима")
    hdoc = doc.sections[0].header
    htext = "\n".join(p.text for p in hdoc.paragraphs) + \
            "\n".join(c.text for t in hdoc.tables for r in t.rows for c in r.cells)
    miss = [l for l in lines if E._sanitize_hf(l) not in E._sanitize_hf(htext)]
    return (not miss, f"строк header: {len(lines)}, отсутствуют: {miss[:2]}")


def t_footer(spec, doc, text):
    hf = (spec.get("header_footer") or {}).get("footer") or {}
    lines = [it.get("text", "") for it in hf.get("paragraphs", []) if it.get("text")]
    fdoc = doc.sections[0].footer
    ftext = "\n".join(p.text for p in fdoc.paragraphs) + \
            "\n".join(c.text for t in fdoc.tables for r in t.rows for c in r.cells)
    miss = [l for l in lines if "PAGE" in l or E._sanitize_hf(l) not in E._sanitize_hf(ftext)]
    return (not miss, f"строк footer: {len(lines)}, отсутствуют: {miss[:2]}")


def t_page_number(spec, doc, text):
    fdoc = doc.sections[0].footer
    fld = any("PAGE" in (p._p.xml or "") for t in fdoc.tables for r in t.rows
              for c in r.cells for p in c.paragraphs)
    return (fld, "поле PAGE в footer" if fld else "поля PAGE нет в footer")


def t_heading(spec, doc, text):
    heads = [p for p in doc.paragraphs if p.style.name.lower().startswith(("heading", "заголовок"))]
    lv = {p.style.name for p in heads}
    return (len(heads) >= 7 and any("1" in s for s in lv),
            f"заголовков: {len(heads)}, стили: {sorted(lv)[:4]}")


def t_numbered_heading(spec, doc, text):
    # нумерация H1 — на уровне СТИЛЯ (numPr в стиле), не в тексте
    h1 = [p for p in doc.paragraphs if p.style.name.endswith("1") and p.text.strip()]
    if not h1:
        return (False, "H1 не найдены")
    ok = all(bool(p.style.element.xpath(".//w:numPr")) for p in h1)
    fmts = [n.get("format") for n in spec.get("numbering", []) if isinstance(n, dict)]
    return (ok, f"H1 со style-numPr: {sum(1 for p in h1 if p.style.element.xpath('.//w:numPr'))}/{len(h1)}; форматы spec: {fmts[:3]}")


def t_subfunctions(spec, doc, text):
    subs = re.findall(r"\[ПОДФУНКЦИЯ \d+", text)
    exp = spec["density"]["business_logic_subfunctions"]
    return (len(subs) == exp, f"подфункций: {len(subs)}/{exp}")


def _shots(text):
    # обе формы плейсхолдера: старая «[МЕСТО ДЛЯ СКРИНШОТА]» и новая
    # «[СКРИНШОТ: вставьте изображение]» (два абзаца, Прогон #7)
    return (text.count("[МЕСТО ДЛЯ СКРИНШОТА]")
            + text.count("[СКРИНШОТ: вставьте изображение]"))


def t_figure(spec, doc, text):
    shots = _shots(text)
    exp = spec["density"]["screenshots_total"]
    return (shots == exp, f"мест под скриншоты: {shots}/{exp}")


def t_figure_caption(spec, doc, text):
    caps = len(re.findall(r"\[Рисунок —? ОПИСАНИЕ\]", text))
    shots = _shots(text)
    return (caps == shots and caps > 0, f"подписей: {caps} при скриншотах: {shots}")


def t_table_glossary(spec, doc, text):
    for t in doc.tables:
        head = t.rows[0].cells[0].text.strip().lower() if t.rows else ""
        if head.startswith("термин"):
            return (len(t.rows) == spec["density"]["tables"][0]["rows"],
                    f"глоссарий: {len(t.rows)} строк (эталон {spec['density']['tables'][0]['rows']})")
    return (False, "глоссарий (таблица «Термин/сокращение») не найдена")


def t_table_rights(spec, doc, text):
    for t in doc.tables:
        head = " ".join(c.text.lower() for c in t.rows[0].cells)
        if "роль" in head and ("должность" in head or "профиль" in head):
            return (True, f"таблица прав: {len(t.rows)}x{len(t.rows[0].cells)}")
    return (False, "таблица прав не найдена (правило большинства нарушено?)")


def t_table_testing(spec, doc, text):
    for t in doc.tables:
        head = " ".join(c.text.lower() for c in t.rows[0].cells)
        if "действие" in head and "результат" in head:
            return (True, f"таблица тестирования: {len(t.rows)}x{len(t.rows[0].cells)}")
    return (False, "таблица тестирования не найдена")


def t_skeleton_majority(spec, doc, text):
    def walk(nodes):
        for n in nodes:
            if n.get("level") in (1, 2) and not n.get("title", "").startswith("["):
                yield n["title"]
            yield from walk(n.get("children", []))
    miss = [t for t in walk(spec.get("sections", [])) if t.strip() not in text]
    return (not miss, "все H1/H2 в шаблоне" if not miss else f"нет: {miss[:3]}")


def t_callout_hints(spec, doc, text):
    hints = text.count("ПОДСКАЗКА:")
    return (hints >= 3, f"подсказок-врезок: {hints}")


def t_variations_recorded(spec, doc, text):
    v = spec.get("variations", {})
    return (bool(v.get("presence_rule")) and "excluded_sections" in v,
            f"правило: {v.get('presence_rule')}, исключений: {len(v.get('excluded_sections', []))}")


TESTS = [
    ("title-page", t_title_page), ("approval-sheet", t_approval_sheet),
    ("toc", t_toc), ("header", t_header), ("footer", t_footer),
    ("page-number", t_page_number), ("heading", t_heading),
    ("numbered-heading", t_numbered_heading), ("body", t_subfunctions),
    ("figure", t_figure), ("figure-caption", t_figure_caption),
    ("table", t_table_glossary), ("table-rights", t_table_rights),
    ("table-testing", t_table_testing), ("skeleton-majority", t_skeleton_majority),
    ("note-block", t_callout_hints), ("variations", t_variations_recorded),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="все тесты по порядку")
    ap.add_argument("--random", type=int, metavar="N", help="N случайных тестов в случайном порядке")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--require-samples", action="store_true",
                    help="завершиться с кодом 2, если нет DOCX-образцов")
    args = ap.parse_args()

    if args.random:
        rnd = random.Random(args.seed)
        picked = rnd.sample(TESTS, min(args.random, len(TESTS)))
    else:
        picked = TESTS

    samples = [f for f in sorted(glob.glob(os.path.join(SAMPLES, "*.docx")))
               if not os.path.basename(f).startswith("~$")]
    out = os.path.join(ROOT, "tests", "results")
    os.makedirs(out, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if not samples:
        # Элементные тесты — data-driven: без образцов проверять нечего.
        # Без --require-samples это мягкий SKIP; полный прогон требует образцы.
        msg = (f"[SKIP] element tests: no samples in {SAMPLES} — "
               "drop your own DOCX there to run the golden checks")
        open(os.path.join(out, f"run-{stamp}.md"), "w", encoding="utf-8").write(msg + "\n")
        print(msg)
        print("ИТОГ: INCOMPLETE (0/0)")
        sys.exit(2 if args.require_samples else 0)

    spec, doc, _ = spec_and_doc()
    text = all_text(doc)

    lines = [f"# Элементные тесты — {stamp}",
             f"режим: {'random ' + str(args.random) if args.random else 'all'}"
             f"{', seed=' + str(args.seed) if args.seed is not None else ''}", ""]
    failed = 0
    for eid, fn in picked:
        try:
            ok, msg = fn(spec, doc, text)
        except Exception as e:
            ok, msg = False, f"исключение: {e}"
        failed += (not ok)
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {eid}: {msg}")
        print(f"[{'PASS' if ok else 'FAIL'}] {eid}: {msg}")
    lines += ["", f"ИТОГ: {'PASS' if failed == 0 else 'FAIL'} "
              f"({len(picked) - failed}/{len(picked)})"]
    lines.append(f"ИТОГ: {'PASS' if failed == 0 else 'FAIL'} ({len(picked) - failed}/{len(picked)})")
    out = os.path.join(ROOT, "tests", "results")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"run-{stamp}.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    print("отчёт:", path)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
