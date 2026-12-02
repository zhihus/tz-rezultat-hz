# -*- coding: utf-8 -*-
"""Тест check_skills (preflight): grilling, tz-1c-style, Unica.

Негатив (до фикса): check_skills отсутствует → AttributeError.
Позитив: оба скилла найдены в одной из установок → OK; отсутствующий →
FAIL + ДЕЙСТВИЕ «установить». Unica НЕ проверяется здесь — её диагностика
вынесена в check_unica (кэш/рантайм/сеть/прокси).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def mk_skills_base(root, *names):
    for n in names:
        os.makedirs(os.path.join(root, n), exist_ok=True)
        open(os.path.join(root, n, "SKILL.md"), "w", encoding="utf-8").write("test")
    return root


# негатив/позитив: все скиллы на месте → OK (Unica здесь не печатается)
work = tempfile.mkdtemp(prefix="work-")
tmp = tempfile.mkdtemp(prefix="skills-ok-")
base = mk_skills_base(tmp, "grilling", "tz-1c-style")
out = " ".join(preflight.check_skills(work, extra_bases=[base]))
run("all-installed-ok", "[OK  ] skills" in out and "grilling" in out and "tz-1c-style" in out)
# Unica больше НЕ в check_skills — её проверяет check_unica (скриптовая
# диагностика кэша/рантайма/сети); строки «проверить в чате» нет.
run("unica-not-in-skills", "Unica" not in out and "чат" not in out)

# негатив: grilling отсутствует, bundle пуст → FAIL + ДЕЙСТВИЕ
tmp = tempfile.mkdtemp(prefix="skills-miss-")
base = mk_skills_base(tmp, "tz-1c-style")
bundle = tempfile.mkdtemp(prefix="bundle-empty-")
out = " ".join(preflight.check_skills(work, extra_bases=[base],
                                      bundle_dir=bundle))
run("missing-skill-fail", "FAIL" in out and "grilling" in out and "ДЕЙСТВИЕ" in out)

# портативность (урок 2026-11-19): скилл отсутствует, но есть в bundle →
# префлайт копирует сам в первую базу (рабочую папку), статус ИСПРАВЛЕНО
tmp = tempfile.mkdtemp(prefix="skills-bundle-")
base = mk_skills_base(tmp, "tz-1c-style")
bundle = tempfile.mkdtemp(prefix="bundle-full-")
for n in ("grilling", "tz-1c-style"):
    mk_skills_base(bundle, n)
out = " ".join(preflight.check_skills(work, extra_bases=[base],
                                      bundle_dir=bundle))
run("bundle-copied", "ИСПРАВЛЕНО" in out and "grilling" in out
    and os.path.isfile(os.path.join(base, "grilling", "SKILL.md")))
run("bundle-no-fail", "FAIL" not in out)
# tz-1c-style уже стояла — копирование НЕ трогает установленную
run("installed-not-touched",
    not any("tz-1c-style" in ln and "ИСПРАВЛЕНО" in ln
            for ln in preflight.check_skills(work,
                                             extra_bases=[base],
                                             bundle_dir=bundle)))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
