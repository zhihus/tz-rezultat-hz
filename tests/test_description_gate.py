# -*- coding: utf-8 -*-
"""Тест гейта описания доработки (openspec description-gate-script).

Дефект sess_b6a7f172 (2026-11-22): агент начал Шаг 2 без реального
описания доработки — сам выбрал доработку по скану. Текстовые инструкции
пропускаются; механизм — скрипт-гейт `check_description.py --work <рабочая>`:
файл `описание_доработки.md` в корне рабочей папки отсутствует / является
заглушкой / короче порога → код 42 + ДОСЛОВНОЕ предписание (как find_config);
реальное описание → код 0.

Негатив: нет файла, маркер-заглушка, короткий текст → 42.
Позитив: реальное описание → 0.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                      "scripts", "check_description.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def run_gate(files):
    work = tempfile.mkdtemp(prefix="desc-gate-")
    for name, text in files.items():
        open(os.path.join(work, name), "w", encoding="utf-8").write(text)
    p = subprocess.run([sys.executable, "-I", SCRIPT, "--work", work],
                       capture_output=True)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    return p.returncode, out


# негатив: скрипта ещё нет — красный
rc, out = run_gate({})
run("missing-file-42", os.path.exists(SCRIPT) and rc == 42)
run("missing-file-verbatim", os.path.exists(SCRIPT) and
    "РОВНО ОДИН вопрос" in out and "Опишите доработку" in out)

rc, out = run_gate({"описание_доработки.md": "Впишите сюда описание доработки"})
run("placeholder-42", os.path.exists(SCRIPT) and rc == 42)

rc, out = run_gate({"описание_доработки.md": "Короткое описание."})
run("short-42", os.path.exists(SCRIPT) and rc == 42)

# позитив
real = ("В расширении «Ромашка» в форме подбора планов лимитов обработки "
        "«Подбор планов лимитов» отбор динамического списка «Список» по ЦФО "
        "устанавливается только при открытии формы с параметром «ЦФО». "
        "Нужно сделать отбор управляемым из формы: добавить поле «ЦФО» в "
        "шапку формы с интерактивной установкой и снятием отбора.")
rc, out = run_gate({"описание_доработки.md": real})
run("real-0", os.path.exists(SCRIPT) and rc == 0)
run("real-no-verbatim", "РОВНО ОДИН" not in out)

# дословное предписание живёт только в скрипте (без дублей в SKILL.md)
sk = open(os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                       "SKILL.md"), encoding="utf-8").read()
run("verbatim-only-in-script", sk.count("РОВНО ОДИН") == 0)
run("skill-gate-line", "check_description.py" in sk)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
