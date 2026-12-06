# -*- coding: utf-8 -*-
"""Тесты генератора и реестра зависимостей (W01, deps-template/deps-walk).

Проверяет: детерминированность генерации, уникальность id, корректность фаз,
сохранение порядка и секций, отклонение невалидных деклараций, parity
generated-файла с шаблоном и отсутствие потери существующих зависимостей.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import gen_deps  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


TEMPLATE = os.path.join(SKILL, "references", "deps.template.ru.yaml")
GENERATED = os.path.join(SKILL, "references", "deps.yaml")

EXPECTED_IDS = [
    "unica.plugin", "unica.runtime", "unica.v8project",
    "skill.grilling", "skill.tz-1c-style", "skill.tz-rezultat-hz",
    "runtime.bootstrap", "runtime.pinned-packages",
    "rendering.word-com", "rendering.libreoffice",
    "tools.powershell", "tools.wscript",
]
EXPECTED_PHASES = {i: "A" for i in EXPECTED_IDS}
EXPECTED_PHASES["unica.v8project"] = "B"
EXPECTED_SECTIONS = ["unica", "skills", "runtime", "rendering", "tools"]

# --- 1. Реальный путь: шаблон валиден, generated совпадает ---
entries = gen_deps.load_template_full(TEMPLATE)
run("шаблон валиден", len(entries) == 12)
ids = [m["id"] for _s, m in entries]
run("порядок id как задумано", ids == EXPECTED_IDS)
run("id уникальны", len(set(ids)) == len(ids))
run("фазы соответствуют ожидаемым",
    all(m["phase"] == EXPECTED_PHASES[m["id"]] for _s, m in entries))
sections = [s for s, _m in entries]
run("секции сохраняются в порядке деклараций",
    list(dict.fromkeys(sections)) == EXPECTED_SECTIONS)

gen = gen_deps.load_generated(GENERATED)
run("generated читается", len(gen) == 12)
run("generated совпадает с шаблоном по составу id",
    [m["id"] for _s, m in gen] == ids)
run("parity: verify_generated пуст", gen_deps.verify_generated(TEMPLATE, GENERATED) == [])

# --- 2. Детерминированность: две генерации дают одинаковый текст ---
tmp = tempfile.mkdtemp(prefix="gen-deps-")
out1 = os.path.join(tmp, "d1.yaml")
out2 = os.path.join(tmp, "d2.yaml")
with open(out1, "w", encoding="utf-8") as f:
    f.write(gen_deps.build_ready(entries))
with open(out2, "w", encoding="utf-8") as f:
    f.write(gen_deps.build_ready(entries))
run("детерминированная генерация (2 прохода)",
    open(out1, encoding="utf-8").read() == open(out2, encoding="utf-8").read())
run("generated равен свежей генерации",
    open(GENERATED, encoding="utf-8").read() == open(out1, encoding="utf-8").read())

# --- 3. Невалидные декларации отклоняются ---
def expect_invalid(mutator, label):
    bad = tempfile.mkdtemp(prefix="gen-deps-bad-")
    bad_path = os.path.join(bad, "t.yaml")
    data = open(TEMPLATE, encoding="utf-8").read()
    try:
        import yaml
        parsed = yaml.safe_load(data)
        mutator(parsed)
        with open(bad_path, "w", encoding="utf-8") as f:
            f.write(yaml.safe_dump(parsed, allow_unicode=True, sort_keys=False, width=120))
    except Exception:
        # если мутатор не может примениться — просто переписываем вручную
        run(label + " (setup)", False)
        return
    try:
        gen_deps.load_template_full(bad_path)
        run(label, False)
    except ValueError:
        run(label, True)


def mut_dup_id(p):
    p["unica"][1]["id"] = p["unica"][0]["id"]


def mut_bad_phase(p):
    p["unica"][0]["phase"] = "C"


def mut_unknown_key(p):
    p["unica"][0]["status"] = "OK"


def mut_missing_id(p):
    del p["unica"][0]["id"]


def mut_required_disabled(p):
    p["unica"][0]["enabled"] = False


def mut_bad_required(p):
    p["unica"][0]["required"] = "yes"


def mut_bad_platforms(p):
    p["unica"][0]["platforms"] = "win-x64"


def mut_missing_required(p):
    del p["unica"][0]["required"]


def mut_bad_id_type(p):
    p["unica"][0]["id"] = 123


def mut_bad_name_type(p):
    p["unica"][0]["name"] = 42


def mut_lowercase_phase(p):
    p["unica"][0]["phase"] = "a"


def mut_empty(p):
    p["unica"] = []


for label, mut in (
    ("дубликат id отклоняется", mut_dup_id),
    ("невалидная фаза отклоняется", mut_bad_phase),
    ("неизвестный ключ отклоняется", mut_unknown_key),
    ("отсутствие id отклоняется", mut_missing_id),
    ("required+disabled отклоняется", mut_required_disabled),
    ("не-boolean required отклоняется", mut_bad_required),
    ("невалидный platforms отклоняется", mut_bad_platforms),
    ("пустая секция отклоняется", mut_empty),
    ("отсутствие required отклоняется", mut_missing_required),
    ("не-строковый id отклоняется", mut_bad_id_type),
    ("не-строковый name отклоняется", mut_bad_name_type),
    ("строчная фаза отклоняется", mut_lowercase_phase),
):
    expect_invalid(mut, label)

# --- 4. Drift: изменённый generated-файл детектируется ---
tmp2 = tempfile.mkdtemp(prefix="gen-deps-drift-")
bad_gen = os.path.join(tmp2, "deps.yaml")
shutil.copyfile(GENERATED, bad_gen)
with open(bad_gen, "a", encoding="utf-8") as f:
    f.write("bogus: true\n")
problems = gen_deps.verify_generated(TEMPLATE, bad_gen)
run("drift детектируется", len(problems) > 0)

tmp3 = tempfile.mkdtemp(prefix="gen-deps-badorder-")
import yaml
parsed = yaml.safe_load(open(GENERATED, encoding="utf-8").read())
parsed["unica"] = list(reversed(parsed["unica"]))
bad_order = os.path.join(tmp3, "deps.yaml")
with open(bad_order, "w", encoding="utf-8") as f:
    f.write("# Generated from deps.template.ru.yaml by scripts/gen_deps.py -- do not edit by hand\n")
    f.write(yaml.safe_dump(parsed, allow_unicode=True, sort_keys=False, width=120))
problems2 = gen_deps.verify_generated(TEMPLATE, bad_order)
run("порядок несоответствия детектируется", len(problems2) > 0)

# --- 4b. Невалидный generated-файл: ошибки валидации, не silent-accept ---
import yaml as _yaml

bad_gen_lowercase = os.path.join(tempfile.mkdtemp(prefix="gen-deps-badgen-"), "deps.yaml")
_parsed = _yaml.safe_load(open(GENERATED, encoding="utf-8").read())
_parsed["unica"][0]["phase"] = "a"
with open(bad_gen_lowercase, "w", encoding="utf-8") as f:
    f.write("# Generated from deps.template.ru.yaml by scripts/gen_deps.py -- do not edit by hand\n")
    f.write(_yaml.safe_dump(_parsed, allow_unicode=True, sort_keys=False, width=120))
try:
    gen_deps.load_generated(bad_gen_lowercase)
    run("строчная фаза в generated отклоняется", False)
except ValueError:
    run("строчная фаза в generated отклоняется", True)

bad_gen_missing = os.path.join(tempfile.mkdtemp(prefix="gen-deps-badgen2-"), "deps.yaml")
_parsed2 = _yaml.safe_load(open(GENERATED, encoding="utf-8").read())
del _parsed2["unica"][0]["required"]
with open(bad_gen_missing, "w", encoding="utf-8") as f:
    f.write("# Generated from deps.template.ru.yaml by scripts/gen_deps.py -- do not edit by hand\n")
    f.write(_yaml.safe_dump(_parsed2, allow_unicode=True, sort_keys=False, width=120))
try:
    gen_deps.load_generated(bad_gen_missing)
    run("отсутствие required в generated отклоняется", False)
except ValueError:
    run("отсутствие required в generated отклоняется", True)

bad_gen_verify = gen_deps.verify_generated(TEMPLATE, bad_gen_lowercase)
run("verify детектирует невалидный generated", len(bad_gen_verify) > 0)

# --- 5. Полностью перегенерированный файл соответствует шаблону ---
tmp4 = tempfile.mkdtemp(prefix="gen-deps-re-")
rebuilt = os.path.join(tmp4, "deps.yaml")
with open(rebuilt, "w", encoding="utf-8") as f:
    f.write(gen_deps.build_ready(gen_deps.load_template_full(TEMPLATE)))
run("перегенерация = текущий файл",
    open(rebuilt, encoding="utf-8").read() == open(GENERATED, encoding="utf-8").read())
run("verify на перегенерированном", gen_deps.verify_generated(TEMPLATE, rebuilt) == [])

shutil.rmtree(tmp, ignore_errors=True)
shutil.rmtree(tmp2, ignore_errors=True)
shutil.rmtree(tmp3, ignore_errors=True)
shutil.rmtree(tmp4, ignore_errors=True)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
