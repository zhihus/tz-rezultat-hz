# -*- coding: utf-8 -*-
"""Тест check_skills (preflight): tz-1c-style (+ grilling как компонент рантайма).

PF-08 (2026-12): grilling больше НЕ скилл из bundle — это компонент рантайма
Bootstrap (см. _grilling_runtime_check); авто-развёртывание из bundle
остаётся только для скилла tz-1c-style. Процесс установки grilling — Bootstrap.

Позитив: tz-1c-style найден → OK.
Негатив: tz-1c-style отсутствует и есть в bundle → авто-копирование в базу
(ИСПРАВЛЕНО) + FAIL нет. Установленный tz-1c-style не трогается.
grilling в этом тестовом окружении — сведений о рантайме нет → WARN
(анализ НЕ ПОЛНОЦЕННЫЙ), а не FAIL.
"""
import os
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


_SKILL_REQUIRED = {"tz-1c-style": ("SKILL.md", "style-card.md")}


def mk_skills_base(root, *names):
    for n in names:
        os.makedirs(os.path.join(root, n), exist_ok=True)
        for f in _SKILL_REQUIRED.get(n, ("SKILL.md",)):
            open(os.path.join(root, n, f), "w", encoding="utf-8").write("test")
    return root


# позитив: все скиллы на месте → ок (grilling — WARN: рантайм неизвестен)
work = tempfile.mkdtemp(prefix="work-")
tmp = tempfile.mkdtemp(prefix="skills-ok-")
base = mk_skills_base(tmp, "tz-1c-style")
out = " ".join(preflight.check_skills(work, extra_bases=[base]))
run("all-installed-ok", "[OK  ] skills" in out and "tz-1c-style" in out)
run("unica-not-in-skills", "Unica" not in out and "чат" not in out)

# негатив: tz-1c-style отсутствует, bundle пуст → FAIL + ДЕЙСТВИЕ
tmp = tempfile.mkdtemp(prefix="skills-miss-")
base = mk_skills_base(tmp)
bundle = tempfile.mkdtemp(prefix="bundle-empty-")
out = " ".join(preflight.check_skills(work, extra_bases=[base],
                                     bundle_dir=bundle))
run("missing-skill-fail", "FAIL" in out and "tz-1c-style" in out and "ДЕЙСТВИЕ" in out)

# Phase A: bundle availability must not create a project-local installation.
tmp = tempfile.mkdtemp(prefix="skills-phase-a-")
base = mk_skills_base(tmp)
bundle = tempfile.mkdtemp(prefix="bundle-phase-a-")
mk_skills_base(bundle, "tz-1c-style")
out = " ".join(preflight._skill_check(
    "tz-1c-style", work, extra_bases=[base],
    bundle_dir=bundle, read_only=True))
run("phase-a-bundle-not-deployed", "FAIL" in out and "Phase A" in out
    and not os.path.exists(os.path.join(base, "tz-1c-style")))

with mock.patch.object(preflight, "_skill_check") as skill_check:
    preflight._deps_dispatch("tz-1c-style", work, {"phase": "A"})
    skill_check.assert_called_once_with("tz-1c-style", work, read_only=True)

# портативность (урок 2026-11-19): скилл отсутствует, но есть в bundle →
# префлайт копирует сам в первую базу, статус ИСПРАВЛЕНО
tmp = tempfile.mkdtemp(prefix="skills-bundle-")
base = mk_skills_base(tmp)
bundle = tempfile.mkdtemp(prefix="bundle-full-")
for n in ("tz-1c-style",):
    mk_skills_base(bundle, n)
out = " ".join(preflight.check_skills(work, extra_bases=[base],
                                     bundle_dir=bundle))
run("bundle-copied", "ИСПРАВЛЕНО" in out and "tz-1c-style" in out
    and os.path.isfile(os.path.join(base, "tz-1c-style", "SKILL.md")))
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
