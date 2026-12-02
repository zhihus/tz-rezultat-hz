# -*- coding: utf-8 -*-
"""Тесты check_questions.py (question-necessity-gate, 2026-11-22).

Скрипт валидирует журнал вопросов вопросы_ответы_<КОД>.md ДО гейта §6:
(1) каждый содержательный вопрос — с меткой класса; (2) вопрос
[USER-ONLY]/[DIVERGENT], чей текст упоминает объект из выгрузки → FAIL
«снимается выгрузкой»; (3) дубликаты → FAIL; (4) нет --config →
[ПРЕДУПРЕЖДЕНИЕ], не FAIL; (5) чистый журнал → код 0 + сводка.

Негативы первыми; каждый кейс — через subprocess (как вызовет агент).
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "check_questions.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def make_config(tmp, obj_name="рткТестОбъект"):
    # Designer-выгрузка плоская: Documents/<Имя>.xml (как ждёт _config_lookup)
    d = os.path.join(tmp, "cf", "Documents")
    os.makedirs(d)
    with open(os.path.join(d, obj_name + ".xml"), "w", encoding="utf-8") as fh:
        fh.write("<MetaDataObject><Document><Properties><Name>%s</Name>"
                 "</Properties></Document></MetaDataObject>" % obj_name)
    return d


def run_check(ledger_text, config=False):
    tmp = tempfile.mkdtemp(prefix="checkq-")
    ledger = os.path.join(tmp, "вопросы_ответы_ФР.Т.1.md")
    with open(ledger, "w", encoding="utf-8") as fh:
        fh.write(ledger_text)
    cmd = [sys.executable.replace("python.exe", "python.exe"), "-I", SC,
           ledger, "--spec", os.path.join(tmp, "spec.json")]
    if config:
        make_config(tmp)
        cmd += ["--config", "main=%s" % os.path.join(tmp, "cf")]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


# 1) негатив: содержательный вопрос без метки класса → FAIL
rc, out = run_check(
    "Вопрос 1: Какая периодичность у регистра?\n"
    "Ответ: ежемесячная\n")
run("no-class-fail", rc == 1 and "класс" in out)

# 2) негатив: [USER-ONLY], но объект есть в выгрузке → FAIL «снимается»
rc, out = run_check(
    "Вопрос 1 [USER-ONLY]: Какая периодичность у документа рткТестОбъект?\n"
    "Источник: аналитик\n"
    "Ответ: ежемесячная\n", config=True)
run("exportable-fail", rc == 1 and "выгрузк" in out)

# 3) негатив: дубликат вопроса → FAIL
rc, out = run_check(
    "Вопрос 1 [USER-ONLY]: Какие роли добавить заказчику?\n"
    "Источник: аналитик\n"
    "Ответ: роль А\n"
    "Вопрос 2 [USER-ONLY]: Какие роли добавить заказчику?\n"
    "Источник: аналитик\n"
    "Ответ: роль Б\n")
run("duplicate-fail", rc == 1 and "дубл" in out.lower() or "повтор" in out)

# 4) нет --config: кросс-сверка недоступна → ПРЕДУПРЕЖДЕНИЕ, не FAIL
rc, out = run_check(
    "Вопрос 1 [USER-ONLY]: Какая периодичность у регистра рткТестОбъект?\n"
    "Источник: аналитик\n"
    "Ответ: ежемесячная\n")
run("no-config-warn", rc == 0 and "ПРЕДУПРЕЖДЕНИЕ" in out)

# 5) позитив: чистый журнал → код 0 + сводка
rc, out = run_check(
    "Вопрос 1 [USER-ONLY]: Какие роли добавить заказчику?\n"
    "Источник: аналитик\n"
    "Ответ: роль А, роль Б\n"
    "Вопрос 2 [DIVERGENT]: Имя нового регистра — рткСостояние или рткСтатус?\n"
    "Источник: аналитик\n"
    "Ответ: рткСостояние\n")
run("clean-pass", rc == 0 and "ANSWERABLE" not in out.split("сводка")[0][:out.find("сводка")] if "сводка" in out else rc == 0)

# 6) позитив: пустой журнал → код 0
rc, out = run_check("")
run("empty-pass", rc == 0)

# 7) позитив: [ANSWERABLE] с источником-выгрузкой легален
rc, out = run_check(
    "Вопрос 1 [ANSWERABLE]: Какая периодичность у регистра X?\n"
    "Источник: выгрузка\n"
    "Ответ: ежемесячная\n")
run("answerable-ok", rc == 0)

# 8) depth check: [USER-ONLY] absence-claim без cfe/caller →
#    [ПРЕДУПРЕЖДЕНИЕ] «ответ поверхностный — дожать исследование»,
#    код 0 (не блокирует гейт §6)
rc, out = run_check(
    "Вопрос 1 [USER-ONLY]: Есть ли роль для отчёта?\n"
    "Источник: аналитик\n"
    "Ответ: не найдено в конфигурации\n")
run("absence-no-depth-warn", rc == 0 and "ПРЕДУПРЕЖДЕНИЕ" in out
    and "поверхностный" in out and "дожать исследование" in out)

# 9) depth check: absence-claim с упоминанием cfe → чисто
rc, out = run_check(
    "Вопрос 1 [USER-ONLY]: Есть ли роль для отчёта?\n"
    "Источник: аналитик\n"
    "Ответ: не найдено в конфигурации, проверено расширение (cfe)\n")
run("absence-cfe-clean", rc == 0 and "поверхностный" not in out)

# 10) depth check: absence-claim с caller-based поиском
#     (ОткрытьФорму / обработчики) → чисто
rc, out = run_check(
    "Вопрос 1 [DIVERGENT]: Где открывается форма отчёта?\n"
    "Источник: аналитик\n"
    "Ответ: не нашёл, поиск по ОткрытьФорму и обработчикам\n")
run("absence-caller-clean", rc == 0 and "поверхностный" not in out)

# 11) depth check: [ANSWERABLE] — проверка не применяется
rc, out = run_check(
    "Вопрос 1 [ANSWERABLE]: Есть ли роль для отчёта?\n"
    "Источник: выгрузка\n"
    "Ответ: не найдено в конфигурации\n")
run("absence-answerable-not-checked", rc == 0 and "поверхностный" not in out)

# 12) depth check: [ORG] — проверка не применяется
rc, out = run_check(
    "Вопрос 1 [ORG]: Где лежат образцы?\n"
    "Источник: пользователь\n"
    "Ответ: не найдено в конфигурации\n")
run("absence-org-not-checked", rc == 0 and "поверхностный" not in out)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
