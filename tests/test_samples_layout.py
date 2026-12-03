# -*- coding: utf-8 -*-
"""Тест preflight.check_samples_layout: классификация образцов по типу
(урок 2026-11-20, sess_54d8495b — бизнес и тех-образцы лежали вперемешку
в references/, модель не смогла чётко их разделить и «тупила»).

Раскладка-эталон (решение 2026-11-20, обе подпапки в references/):
references/business/ — ТОЛЬКО бизнес-образцы
(«Заказчик_ТЗ_{КОД}_V{ВЕРСИЯ}»), references/tech/ — ТОЛЬКО тех-образцы
(«Приложение к ТЗ {КОД}_V{ВЕРСИЯ}»). Именования — маленькими буквами.

Негатив (до фикса): смешанная папка никто не ловит; бизнес в корне
references/ — не на своём месте.
Позитив: тех-файл из references/ → references/tech/ (ИСПРАВЛЕНО),
бизнес-файл из references/tech/ → references/business/ (ИСПРАВЛЕНО),
не-образец DOCX → WARN, lock-файл игнорируется.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "scripts"))
import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="samples-")
refs = os.path.join(work, "references")
tech = os.path.join(refs, "tech")
os.makedirs(tech)
# смешанная раскладка (как в живом прогоне 2026-11-20)
open(os.path.join(refs, "Ромашка_ТЗ_ФР.000.00.00.0-47_V1.docx"), "w").write("b")
open(os.path.join(refs, "Приложение к ТЗ ФР.000.00.00.0-47_V2.docx"), "w").write("t")
open(os.path.join(tech, "Приложение к ТЗ ФР.000.00.00.0-63_V1.docx"), "w").write("t")
open(os.path.join(tech, "Ромашка_ТЗ_ФР.000.00.00.0-15_V2.docx"), "w").write("b")
open(os.path.join(refs, "~$иложение к ТЗ X.docx"), "w").write("lock")
open(os.path.join(refs, "не-образец.docx"), "w").write("u")

out = preflight.check_samples_layout(work)

biz = os.path.join(refs, "business")

# тех из корня references/ → references/tech/
run("tech-moved-to-tech",
    os.path.isfile(os.path.join(tech, "Приложение к ТЗ ФР.000.00.00.0-47_V2.docx")))
# бизнес из references/tech/ → references/business/
run("business-moved-to-business",
    os.path.isfile(os.path.join(biz, "Ромашка_ТЗ_ФР.000.00.00.0-15_V2.docx")))
# бизнес из корня references/ → references/business/
run("business-from-root-moved",
    os.path.isfile(os.path.join(biz, "Ромашка_ТЗ_ФР.000.00.00.0-47_V1.docx")))
run("mixed-flagged",
    any("ИСПРАВЛЕНО" in ln or "FAIL" in ln for ln in out))
run("lock-ignored",
    os.path.isfile(os.path.join(refs, "~$иложение к ТЗ X.docx")))
run("unknown-warn",
    any("WARN" in ln and "не-образец" in ln for ln in out))
# повторный прогон — раскладка чиста, перемещений нет
out2 = preflight.check_samples_layout(work)
run("clean-second-run",
    not any("ИСПРАВЛЕНО" in ln for ln in out2)
    and any("чиста" in ln for ln in out2))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
