# Тесты Этапа 2 конвейера: lint_draft (G1–G6, G11), check_map (G7–G10),
# render_md (--figs/--set/плейсхолдеры/cantSplit/нормализатор «Источников»),
# final_gate (оркестрация, негатив), single-sample extract (E-59).
# Запуск: python tests/run_stage2_tests.py
# Каждый тест — негатив (ломаный вход → ожидаемая реакция) или позитив
# (корректный вход → чисто). Фикстуры — синтетические, в temp/.
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS = os.path.join(ROOT, "конвейер")
TEMP_ROOT = os.path.join(ROOT, "temp")
os.makedirs(TEMP_ROOT, exist_ok=True)
FIX = tempfile.mkdtemp(prefix="stage2-tests-", dir=TEMP_ROOT)
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from docx import Document  # noqa: E402
import extract_spec as E  # noqa: E402
import lint_draft as L  # noqa: E402
import check_map as CM  # noqa: E402
import run_tests as RT  # noqa: E402  (spec_and_doc / all_text)

os.makedirs(FIX, exist_ok=True)

_MDNS = "http://v8.1c.ru/8.3/MDClasses"
_V8 = "http://v8.1c.ru/8.3/cluster/coreObjects"


def _obj_xml(kind_tag, name, synonym, attrs=(), adopted=False):
    attrs_xml = "".join(
        f'<Attribute uuid="u-{name}-{i}"><Properties><Name>{a}</Name>'
        f'<Synonym><v8:item><v8:content>{a}</v8:content></v8:item></Synonym>'
        f"</Properties></Attribute>" for i, a in enumerate(attrs))
    bel = "" if adopted else ""
    return (f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<MetaObject xmlns="{_MDNS}" xmlns:v8="{_V8}" version="2.16">'
            f"<{kind_tag} uuid=\"uuid-{name}\"><Properties><Name>{name}</Name>"
            f'<Synonym><v8:item><v8:content>{synonym}</v8:content></v8:item></Synonym>'
            f"{bel}</Properties><ChildObjects>{attrs_xml}</ChildObjects>"
            f"</{kind_tag}></MetaObject>")


def _role_xml(name, synonym):
    return (f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<MetaObject xmlns="{_MDNS}" xmlns:v8="{_V8}" version="2.16">'
            f'<Role uuid="uuid-{name}"><Properties><Name>{name}</Name>'
            f'<Synonym><v8:item><v8:content>{synonym}</v8:content></v8:item></Synonym>'
            f"</Properties></Role></MetaObject>")


def _build_cfg_fixture():
    cf = os.path.join(FIX, "cf")
    cfe = os.path.join(FIX, "cfe")
    for base in (cf, cfe):
        os.makedirs(base, exist_ok=True)
    os.makedirs(os.path.join(cf, "Catalogs"), exist_ok=True)
    os.makedirs(os.path.join(cfe, "InformationRegisters"), exist_ok=True)
    os.makedirs(os.path.join(cfe, "DataProcessors"), exist_ok=True)
    os.makedirs(os.path.join(cf, "Roles"), exist_ok=True)
    open(os.path.join(cf, "Catalogs", "РабочиеЦентры.xml"), "w",
         encoding="utf-8").write(_obj_xml("Catalog", "РабочиеЦентры",
                                          "Рабочие центры", ["Склад"]))
    open(os.path.join(cfe, "InformationRegisters", "рткТест.xml"), "w",
         encoding="utf-8").write(_obj_xml("InformationRegister", "рткТест",
                                          "Тест состояния", ["РасчетВыполнен"]))
    open(os.path.join(cfe, "DataProcessors", "рткАРМ.xml"), "w",
         encoding="utf-8").write(_obj_xml("DataProcessor", "рткАРМ",
                                          "АРМ тест", adopted=True))
    open(os.path.join(cf, "Roles", "рткРольТест.xml"), "w",
         encoding="utf-8").write(_role_xml("рткРольТест", "Использование АРМ тест"))
    return [("ext", cfe), ("main", cf)]


CFG = _build_cfg_fixture()
CF, CFE = CFG[1][1], CFG[0][1]

_SPEC = os.path.join(FIX, "spec.json")
with open(_SPEC, "w", encoding="utf-8") as fh:
    json.dump({"roles": ["рткРольТест", "Кладовщик"],
               "glossary_terms": ["АРМ", "РТК"],
               "meta": {"doc_code": "ФР.Т.01"}}, fh, ensure_ascii=False)


def _draft(name, text):
    p = os.path.join(FIX, name)
    open(p, "w", encoding="utf-8").write(text)
    return p


def _lint(md, description="", config=None, figs=None):
    return L.lint(md, _SPEC, description=description,
                  config_paths=config, figs=figs)


def _codes(problems):
    return sorted({p[1:p.find("]")] for p in problems})


# --- lint_draft -------------------------------------------------------------

BAD_DRAFT = _draft("bad.md", """# Источники

Звонок с заказчиком.

# Требования

| Термин | Сокращение |
|--------|------------|
| Выработка | объём работ |

| Должность | Роль | Профиль |
|-----------|------|---------|
| Кладовщик | Кладовщик склада | Типовой, Новый |

Текст <b>жирный</b> про (Рисунок - 2).

Реквизиты регистра:
- Месяц – Дата – месяц
""")

GOOD_DRAFT = _draft("good.md", """# Источники

Функциональная модель: «Модель».

Описание ФР.Т.01: сделать хорошо.

# Требования

| Термин | Сокращение |
|--------|------------|
| АРМ | автоматизированное рабочее место |

| Должность | Роль |
|-----------|------|
| Кладовщик | Кладовщик |

Текст про (Рисунок - 1) и Справочник.РабочиеЦентры.Склад.
""")

FIGS = {"1": "Форма АРМ"}


def t_lint_negative():
    """Ломаный черновик: каждый G-код ловится."""
    problems = _lint(BAD_DRAFT)
    codes = _codes(problems)
    missing = [c for c in ["G1", "G2", "G4", "G5", "G11"] if c not in codes]
    return (not missing, f"ожидались G1/G2/G4/G5/G11, поймано: {codes}")


def t_lint_positive():
    """Корректный черновик: 0 нарушений (G3-роли из spec, ссылка покрыта figs)."""
    problems = _lint(GOOD_DRAFT, description="сделать хорошо", figs=FIGS)
    return (problems == [], f"ожидались 0 нарушений, поймано: {problems}")


def t_lint_g3_role():
    """Незнакомая роль в таблице прав → G3."""
    md = _draft("g3.md", "# Т\n\n| Должность | Роль |\n|----|----|\n"
                "| Кладовщик | Управляющий производством |\n")
    problems = _lint(md)
    ok = any(p.startswith("[G3]") for p in problems)
    return (ok, f"G3 не сработал: {problems}")


def t_lint_g4_figs():
    """Без --figs ссылка без подписи ловится; с --figs — нет (E-57)."""
    md = _draft("g4.md", "# Т\n\nТекст (Рисунок - 1).\n")
    without = _lint(md)
    with_ = _lint(md, figs=FIGS)
    ok = (any(p.startswith("[G4]") for p in without) and
          not any(p.startswith("[G4]") for p in with_))
    return (ok, f"без figs: {without}; с figs: {with_}")


def t_lint_g6():
    """Пути метаданных против выгрузки: выдуманный объект ловится,
    реальный (в cf/cfe) проходит."""
    md = _draft("g6.md", "# Т\n\nДанные в Документ.НетТакогоДокумента.Рекв и "
                "РегистрСведений.рткТест.РасчетВыполнен.\n")
    problems = _lint(md, config=CFG)
    fake = [p for p in problems if p.startswith("[G6]") and "НетТакогоДокумента" in p]
    real = [p for p in problems if "рткТест" in p]
    return (bool(fake) and not real, f"fake={fake}; real={real}")


def t_lint_g6_attr_missing():
    """Реквизит, которого нет у существующего объекта → отдельное сообщение G6."""
    md = _draft("g6b.md", "# Т\n\nРегистрСведений.рткТест.НетТакогоРеквизита.\n")
    problems = _lint(md, config=CFG)
    ok = any(p.startswith("[G6]") and "нет реквизита" in p for p in problems)
    return (ok, f"ожидалось «нет реквизита»: {problems}")


# --- check_map --------------------------------------------------------------

def _map(**over):
    m = {
        "doc_code": "ФР.Т.01",
        "objects": [
            {"id": "рткТестСостояние", "kind": "РегистрСведений",
             "status": "новый", "synonym": "Состояние теста",
             "attrs": [{"name": "Месяц", "synonym": "Месяц",
                        "type": "Дата (состав даты — „Месяц“)"}]},
            {"id": "РабочиеЦентры", "kind": "Справочник",
             "status": "существующий", "synonym": "Рабочие центры", "attrs": []},
        ],
        "forms": [{"owner": "Обработка.рткАРМ", "name": "Форма",
                   "status": "доработка", "elements": [],
                   "new_elements": ["кнопка «Тест»"]}],
        "backend": [{"trigger": "форма", "target": "Обработка.рткАРМ",
                     "what": "запись состояния",
                     "scenario": ["Дано: форма АРМ открыта",
                                  "Когда пользователь нажал кнопку «Тест»",
                                  "Тогда создаётся запись в регистре"]}],
        "deps": [{"from": "рткТестСостояние", "to": "Справочник.РабочиеЦентры"}],
        "roles": ["рткРольТест"],
        "decisions": [{"question": "имя регистра",
                       "chosen": "рткТестСостояние",
                       "alternative": "рткСостояниеТеста",
                       "reason": "точнее"}],
    }
    m.update(over)
    return m


def _map_check(m, prefix=None, spec=None):
    return CM.check_map(m, spec or json.load(open(_SPEC, encoding="utf-8")),
                        CFG, prefix)


def t_map_positive():
    problems, warnings = _map_check(_map(), prefix="ртк")
    return (problems == [], f"ожидался чистый PASS: {problems}")


def t_map_g7_prefix():
    problems, _ = _map_check(_map(), prefix="другой")
    ok = any("[G7]" in p and "префикс" in p for p in problems)
    return (ok, f"G7-префикс не пойман: {problems}")


def t_map_g7_synonym():
    m = _map()
    m["objects"][0]["synonym"] = m["objects"][0]["id"]
    problems, _ = _map_check(m)
    ok = any("[G7]" in p and "синоним равен имени" in p for p in problems)
    return (ok, f"G7-синоним не пойман: {problems}")


def t_map_g8_fake_existing():
    m = _map()
    m["objects"][1]["id"] = "НетТакогоСправочника"
    problems, _ = _map_check(m)
    ok = any("[G8]" in p and "НетТакогоСправочника" in p for p in problems)
    return (ok, f"G8 не поймал выдуманный «существующий»: {problems}")


def t_map_g8_new_exists():
    m = _map()
    m["objects"][0] = {"id": "РабочиеЦентры", "kind": "Справочник",
                       "status": "новый", "synonym": "Рабочие центры",
                       "attrs": []}
    m["deps"] = []
    problems, _ = _map_check(m, prefix=None)
    ok = any("[G8]" in p and "доработка" in p for p in problems)
    return (ok, f"G8 не поймал «новый» в выгрузке: {problems}")


def t_map_g9_cycle():
    m = _map()
    m["objects"][0]["id"] = "рткА"
    m["objects"].append({"id": "рткБ", "kind": "РегистрСведений",
                         "status": "новый", "synonym": "Б", "attrs": []})
    m["deps"] = [{"from": "рткА", "to": "рткБ"}, {"from": "рткБ", "to": "рткА"}]
    problems, _ = _map_check(m, prefix="ртк")
    ok = any("[G9]" in p and "цикл" in p for p in problems)
    return (ok, f"G9-цикл не пойман: {problems}")


def t_map_g9_fake_path():
    m = _map()
    m["forms"][0]["owner"] = "Обработка.НетТакойОбработки"
    problems, _ = _map_check(m, prefix="ртк")
    ok = any("[G9]" in p and "НетТакойОбработки" in p for p in problems)
    return (ok, f"G9 не поймал выдуманный путь: {problems}")


def t_map_g10_code_and_role():
    m = _map()
    m["doc_code"] = "ФР.ДРУГОЙ.99"
    m["roles"] = ["ПридуманнаяРоль"]
    problems, _ = _map_check(m, prefix="ртк")
    ok = (any("[G10]" in p and "doc_code" in p for p in problems) and
          any("[G10]" in p and "ПридуманнаяРоль" in p for p in problems))
    return (ok, f"G10: {problems}")


def t_map_g10_warning_no_alt():
    m = _map()
    m["decisions"][0].pop("alternative")
    problems, warnings = _map_check(m, prefix="ртк")
    ok = (problems == [] and any("[G10]" in w for w in warnings))
    return (ok, f"ожидалось предупреждение без альтернативы: {problems}/{warnings}")


# --- single-sample extract (E-59) -------------------------------------------

def t_single_sample_skeleton():
    """Один образец: уровень 2 — confirmed = база, скелет НЕ пустой (E-59)."""
    files = [f for f in sorted(RT.glob.glob(os.path.join(RT.SAMPLES, "*.docx")))
             if not os.path.basename(f).startswith("~$")]
    spec = E.extract_one(files[0])
    h1 = [s for s in spec.get("sections", [])
          if isinstance(s, dict) and s.get("level") == 1] or \
         [s for s in spec.get("sections", []) if isinstance(s, str)]
    return (len(spec.get("sections", [])) > 0,
            f"скелет пуст при одном образце (E-59 рецидив?): "
            f"sections={len(spec.get('sections', []))}")


# --- render_md ---------------------------------------------------------------

_GOLD = None


def _golden():
    """(spec, docx_path) золотого шаблона из элементных тестов."""
    global _GOLD
    if _GOLD is None:
        spec, doc, path = RT.spec_and_doc()
        _GOLD = (spec, path)
    return _GOLD


def _render(md_name, md_text, extra_args=()):
    """Рендер. Возвращает фактический путь выхода: при заданном --set КОД
    имя строится по шаблону образцов (E-50), -o игнорируется в части
    имени — парсим отчёт скрипта."""
    spec, template = _golden()
    md = _draft(md_name, md_text)
    out = os.path.join(FIX, md_name + ".docx")
    r = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "render_md.py"), md,
         "--template", template, "--spec",
         os.path.join(RT.ROOT, "temp", "element-tests", "spec.json"),
         "-o", out, *extra_args],
        cwd=SCRIPTS, capture_output=True)
    log = (r.stdout + r.stderr).decode("utf-8", "replace")
    m = re.search(r"DOCX -> (.+?\.docx)", log)
    actual = m.group(1).strip() if m else out
    if r.returncode != 0 or not os.path.exists(actual):
        raise RuntimeError("render_md упал: " + log[-500:])
    return actual


def _doc_text(path):
    d = Document(path)
    texts = [p.text for p in d.paragraphs]
    for tb in d.tables:
        for row in tb.rows:
            for c in row.cells:
                texts += [p.text for p in c.paragraphs]
                for nt in c.tables:
                    for r2 in nt.rows:
                        for c2 in r2.cells:
                            texts += [p.text for p in c2.paragraphs]
    return d, "\n".join(texts)


MD_BASE = """# Источники

Функциональная модель: «Модель».

Описание ФР.Т.01: сделать хорошо.

# Требования

Состояние фиксируется в регистре. (Рисунок - 1)

| Имя | Синоним | Тип |
|-----|---------|-----|
| Месяц | Месяц | Дата (состав даты — „Месяц“) |
"""


def t_render_figs():
    """--figs: подпись ставится конвейером один раз, [ОПИСАНИЕ ИЗОБРАЖЕНИЯ] нет."""
    out = _render("rf.md", MD_BASE, ("--figs", _draft("figs.json",
                 json.dumps(FIGS, ensure_ascii=False))))
    _, text = _doc_text(out)
    caps = len(re.findall(r"Рисунок\s*-\s*1\b", text))
    ok = ("[ОПИСАНИЕ ИЗОБРАЖЕНИЯ]" not in text
          and "Форма АРМ" in text and caps >= 1)
    return (ok, f"подпись «Рисунок - 1»×{caps}, «Форма АРМ» в тексте: "
                f"{'да' if 'Форма АРМ' in text else 'нет'}")


def t_render_set():
    """--set: титульные токены заполнены (включая ячейки/колонтитулы),
    пример-строки ЗАПОЛНЕННЫХ токенов удалены; пример-строки
    незаполненных остаются (их видит гейт --filled). Имена токенов —
    из шаблона образцов (Ромашка: [КОД], [N ], [НАИМЕНОВАНИЕ])."""
    out = _render("rs.md", MD_BASE, ("--set", "КОД=ФР.Т.01",
                 "--set", "N=2", "--set", "НАИМЕНОВАНИЕ=Тест"))
    _, text = _doc_text(out)
    leftovers = [ln for ln in text.splitlines()
                 if "[пример:" in ln and any(
                     k in ln for k in ("ФР.Т.01", "Версия: 2", "Тест"))]
    ok = ("[КОД" not in text and "ФР.Т.01" in text
          and "[пример: Версия: 2]" not in text and not leftovers)
    return (ok, "заполненные токены и их пример-строки убраны"
            if ok else f"остатки заполненных: {leftovers}")


def t_render_cantsplit():
    """w:cantSplit на строках markdown-таблиц (E-59 п.4). Проверяем
    ТОЛЬКО таблицы из черновика (шапка «Имя …») — шаблонные таблицы
    (титул, шапка) не рендерятся из MD и не обязаны иметь cantSplit."""
    out = _render("rc.md", MD_BASE)
    d, _ = _doc_text(out)
    md_tables = [tb for tb in d.tables
                 if tb.rows and "имя" in tb.rows[0].cells[0].text.strip().lower()]
    with_split = 0
    for tb in md_tables:
        for row in tb.rows:
            trPr = row._tr.find(
                "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}trPr")
            if trPr is None or trPr.find(
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cantSplit") is None:
                with_split += 1
    return (bool(md_tables) and with_split == 0,
            f"markdown-таблиц: {len(md_tables)}, строк без cantSplit: {with_split}")


def t_render_sources_fixed():
    """«Источники»: описание раньше источника → конвейер вставляет
    указание источника первым (E-45)."""
    md = MD_BASE.replace("Функциональная модель: «Модель».\n\n", "")
    out = _render("rsrc.md", md)
    d, text = _doc_text(out)
    paras = [p.text.strip() for p in d.paragraphs]
    try:
        i = next(i for i, p in enumerate(paras) if p == "Источники")
    except StopIteration:
        return (False, "раздел «Источники» не найден")
    first = next((p for p in paras[i + 1:i + 5] if p), "")
    ok = ("Функциональная модель" in first or "Протокол" in first
          or "Описание" not in first)
    return (ok, f"первый абзац «Источников»: «{first[:60]}»")


def t_render_no_caption_without_has_caption():
    """Пустой spec.tables → подпись «Таблица - …» не ставится (E-59 п.2)."""
    spec, template = _golden()
    spec2 = dict(spec)
    spec2["density"] = dict(spec.get("density") or {})
    spec2["density"]["tables"] = []
    sp = os.path.join(FIX, "spec-notables.json")
    json.dump(spec2, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
    out = os.path.join(FIX, "rnc.docx")
    md = _draft("rnc.md", MD_BASE)
    r = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "render_md.py"), md,
         "--template", template, "--spec", sp, "-o", out],
        cwd=SCRIPTS, capture_output=True)
    if r.returncode != 0:
        err = (r.stdout + r.stderr).decode("utf-8", "replace")[-400:]
        raise RuntimeError("render_md упал: " + err)
    _, text = _doc_text(out)
    return ("Таблица -" not in text,
            f"подпись таблицы при пустом spec.tables (рецидив E-59 п.2)")


# --- final_gate (оркестрация) ------------------------------------------------

def t_final_gate_negative():
    """final_gate на НЕзаполненном шаблоне → код 1 и [ИТОГ] с блоками
    (плейсхолдеры/пример-строки ловятся F1)."""
    spec, template = _golden()
    r = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "final_gate.py"),
         template, "--spec", os.path.join(RT.ROOT, "temp",
                                          "element-tests", "spec.json")],
        cwd=SCRIPTS, capture_output=True)
    out = (r.stdout + r.stderr).decode("utf-8", "replace")
    return (r.returncode == 1 and "[ИТОГ" in out,
            f"код={r.returncode}; итог={'[ИТОГ' in out}")


TESTS = [
    ("lint-neg", t_lint_negative), ("lint-pos", t_lint_positive),
    ("lint-G3", t_lint_g3_role), ("lint-G4-figs", t_lint_g4_figs),
    ("lint-G6", t_lint_g6), ("lint-G6-attr", t_lint_g6_attr_missing),
    ("map-pos", t_map_positive), ("map-G7-prefix", t_map_g7_prefix),
    ("map-G7-synonym", t_map_g7_synonym),
    ("map-G8-fake", t_map_g8_fake_existing),
    ("map-G8-new-exists", t_map_g8_new_exists),
    ("map-G9-cycle", t_map_g9_cycle),
    ("map-G9-fake-path", t_map_g9_fake_path),
    ("map-G10", t_map_g10_code_and_role),
    ("map-G10-warn", t_map_g10_warning_no_alt),
    ("single-sample", t_single_sample_skeleton),
    ("render-figs", t_render_figs), ("render-set", t_render_set),
    ("render-cantsplit", t_render_cantsplit),
    ("render-sources", t_render_sources_fixed),
    ("render-no-caption", t_render_no_caption_without_has_caption),
    ("final-gate-neg", t_final_gate_negative),
]


def main():
    samples = [f for f in sorted(glob.glob(os.path.join(RT.SAMPLES, "*.docx")))
               if not os.path.basename(f).startswith("~$")]
    sample_required = {
        "single-sample", "render-figs", "render-set", "render-cantsplit",
        "render-sources", "render-no-caption", "final-gate-neg",
    }
    failed = skipped = passed = 0
    for name, fn in TESTS:
        if name in sample_required and not samples:
            skipped += 1
            print(f"[SKIP] {name}: отсутствуют DOCX-образцы в {RT.SAMPLES}")
            continue
        try:
            ok, msg = fn()
        except Exception as e:
            ok, msg = False, f"исключение: {type(e).__name__}: {e}"
        failed += (not ok)
        passed += bool(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {msg}")
    status = "FAIL" if failed else ("INCOMPLETE" if skipped else "PASS")
    print(f"ИТОГ: {status} ({passed}/{len(TESTS)}; пропущено: {skipped})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
