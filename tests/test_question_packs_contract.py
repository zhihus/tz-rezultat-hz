# -*- coding: utf-8 -*-
"""Presence-контракт правила вопрос-пакетов (question-packs-batching,
2026-11-22).

Проверяет, что в SKILL.md (единственный файл, который модель читает
полностью при старте) закреплено правило пакетов:

1. PACKS RULE — вопросы пользователю выдаются ТОЛЬКО пакетами в трёх
   фиксированных точках ДО создания (content pack перед гейтом §6,
   samples pack в Шаге 5, map pack в Шаге 6); по одному вопросу между
   работой — ЗАПРЕЩЕНО; Self-Grill (§2 п.0) — исключение.
2. В content pack «вопросов больше нет» предшествует «Могу ли я
   начинать?».
3. RESTATE-THE-ANSWER — после каждой отвеченной пакета агент
   перефразирует каждый ответ своими словами на языке конфигурации.
4. ПДн (§2 п.2) — ТОЛЬКО для бизнес-ТЗ; для технического ТЗ пропускается.
5. NEW-OBJECT-NAMES — имена новых интерфейсных объектов — USER-ONLY
   вопросы content pack, задаются ДО гейта §6, никогда не выдумываются
   в Шаге 7.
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
sk_flat = " ".join(sk.split())
sk_low = sk_flat.lower()

# 1) PACKS RULE — три фиксированные точки, запрет interleaving,
#    Self-Grill exempt
run("packs-rule-present", "PACKS RULE" in sk)
run("packs-three-points",
    "content pack" in sk_low and "samples pack" in sk_low
    and "map pack" in sk_low)
run("packs-no-interleaving",
    "interleaving" in sk_low and "FORBIDDEN" in sk)
run("packs-self-grill-exempt", "Self-Grill" in sk and "EXEMPT" in sk)

# 2) «вопросов больше нет» предшествует «Могу ли я начинать?»
i1 = sk_flat.find("вопросов больше нет")
i2 = sk_flat.find("Могу ли я начинать?")
run("packs-order", i1 != -1 and i2 != -1 and i1 < i2)

# 3) RESTATE-THE-ANSWER
run("restate-present",
    "RESTATE-THE-ANSWER" in sk and "in its own words" in sk_flat)

# 4) ПДн — business-only (только бизнес-ТЗ)
run("pdn-business-only",
    "ПДн" in sk and "business-ТЗ" in sk and "skipped for" in sk_flat)

# 5) NEW-OBJECT-NAMES — USER-ONLY, до §6, не в Шаге 7
run("new-object-names",
    "NEW-OBJECT-NAMES" in sk and "USER-ONLY" in sk
    and "never invented in Step 7" in sk_flat)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)