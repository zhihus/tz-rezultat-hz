# -*- coding: utf-8 -*-
"""Presence-контракт методологии аналитика (2026-11-22).

Проверяет, что в скилле существуют механизмы новой методологии и что
существующие вербатим-контракты не задвоены:

1. question-packs §6 — гейт-вопрос verbatim «Переходим к написанию ТЗ?».
2. SKILL.md Шаг 2: глубокое исследование, Self-Grill после исследования,
   «СТРОГО ОДИН вопрос» в вызове, точечное доп. исследование,
   исследование.md, гейт §6, «ноль вопросов ПОСЛЕ гейта».
3. Существующие контракты не задвоены: мегапакет §2 упоминается один раз,
   ПДн-вопрос один, «Провести прожарку?» один.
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


qp = open(os.path.join(S, "references", "question-packs.ru.md"), encoding="utf-8").read()
sk = open(os.path.join(S, "SKILL.md"), encoding="utf-8").read()

qp_flat = " ".join(qp.split())
run("gate-section-6", "## §6" in qp and "переходим к написанию ТЗ?" in qp_flat)
run("gate-variants", "Да, переходи к ТЗ" in qp and "Нет, сначала правки" in qp)
# 2026-11-22: наррация SKILL.md на английском; дословные русские строки
# (вопросы аналитику) сохраняются байт-в-байт.
run("skill-deep-research", "DEEP RESEARCH" in sk)
run("skill-self-grill-order", "Self-Grill" in sk and "after research" in sk)
sk_flat = " ".join(sk.split())
# A1 (прогон -59): «один вызов = один РАУНД» заменил «СТРОГО ОДИН вопрос»
run("skill-one-question", "one call = one ROUND" in sk_flat)
run("skill-targeted-research", "targeted add-on" in sk_flat.lower())
run("skill-research-artifact", "исследование.md" in sk)
run("skill-gate-ref", "Переходим к написанию ТЗ?" in sk or "§6" in sk)
# A2 (прогон -59): правило — о СОДЕРЖАНИИ ТЗ
run("skill-rule-after-gate", "about TZ CONTENT" in sk_flat)

# отсутствие дублей существующих контрактов
run("no-dup-prozharka-q", sk.count("«Провести прожарку?»") == 1)
run("no-dup-pdn", sk.count("Копировать персональные данные") <= 1)
run("no-dup-megapack-word", sk.count("MEGAPACK") == 1)
# 2026-11-22 self-grill-immediate-question: первый вопрос — сразу после «Да»
run("self-grill-immediate",
    "question pool is prepared in advance" in sk_flat.lower()
    and "zero scans" in sk_flat.lower())
# 2026-11-22 answer-consistency-check: самопроверка набора ответов
run("answer-consistency-check",
    "answer set self-check" in sk_flat.lower()
    and "answers vs answers" in sk_flat.lower()
    and "answers vs the change description" in sk_flat.lower()
    and "answers vs the config scan" in sk_flat.lower()
    and "answers vs the research" in sk_flat.lower()
    and "only by the user's explicit answer" in sk_flat.lower())
# 2026-11-22 question-necessity-gate: скриптовый гейт журнала вопросов
run("question-necessity-gate",
    "check_questions.py" in sk
    and "QUESTION NECESSITY GATE" in sk
    and "without a class tag" in sk_flat.lower()
    and "G17" in sk)
run("packs-1-5-intact", all(f"## §{n}" in qp for n in (1, 2, 3, 3, 4, 5)) and "CONFIGURATION — NOT A QUESTION" in qp)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
