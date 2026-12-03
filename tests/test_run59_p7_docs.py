# -*- coding: utf-8 -*-
"""Presence-тест P6/P7/P8 (прогон -59, A1/A2/A6/A3/D10/D11):
- SKILL.md: «один вызов = один РАУНД» (не «СТРОГО ОДИН вопрос»);
  Четвёртое правило — про СОДЕРЖАНИЕ ТЗ; inline-пометки; триггер
  реквизита «типа нет ни в выгрузке, ни в описании»; --doc-type в Шаге 5;
- unica-setup: не-блокирующий фолбэк;
- question-packs §2 п.4 «КОД нового ТЗ» (дополнение; старые пункты
  дословно целы);
- init_project: «НОВОЕ ТЗ» по кодам образцов не печатается.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


sk = open(os.path.join(S, "SKILL.md"), encoding="utf-8").read()
qp = open(os.path.join(S, "references", "question-packs.ru.md"), encoding="utf-8").read()
us = open(os.path.join(S, "references", "unica-setup.ru.md"), encoding="utf-8").read()
init = open(os.path.join(S, "scripts", "init_project.py"), encoding="utf-8").read()

sk_flat = " ".join(sk.split())
# 2026-11-22: наррация SKILL.md/unica-setup на английском; дословные
# русские строки (вопросы аналитику, реплики) сохраняются байт-в-байт.
run("a1-round-not-one-question", "one call = one ROUND" in sk_flat
    and "СТРОГО ОДИН вопрос в вызове" not in sk)
run("a2-fourth-rule-content", "about TZ CONTENT" in sk_flat)
run("a6-inline-marks", "[уточнить по конфигурации:" in sk)
run("a3-rekvizit-trigger", "neither in the export nor in the description" in sk_flat)
run("p8-doc-type-step5", "--doc-type" in sk and "doc_type" in sk)
us_flat = " ".join(us.split())
run("p6-nonblocking-fallback", "non-blocking fallback" in us_flat
    and "unica_task_result" in us_flat)
run("packs-2-4-code-question", "КОД нового ТЗ" in qp and "## §2" in qp)
run("packs-verbatim-intact", "«Какой документ нужно подготовить?»" in qp
    and "«Провести прожарку?»" in qp and "«Начинаю?»" in qp
    and "переходим к написанию ТЗ" in " ".join(qp.split()))
run("d10-init-no-false-new", '"НОВОЕ ТЗ " + code' not in init)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
