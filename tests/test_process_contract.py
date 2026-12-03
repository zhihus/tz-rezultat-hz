# -*- coding: utf-8 -*-
"""Contract tests process-flow (2026-11-23).

1) каждый заголовок Step N в SKILL.md ссылается на process.md (§N);
2) номера/пары заголовков шагов совпадают в references/process.md и
   docs/process-ru.md (1–8, одинаковый порядок);
3) порядок пакетов: content pack до гейта §6 («вопросов больше нет»
   раньше «Могу ли я начинать?»), samples pack до первой сборки (PII до
   extract_spec), map pack — одним пакетом + один перезапуск;
4) stop/resume: SKILL.md содержит процедуру остановки/возобновления и
   требование запускать check_progress.py перед каждым шагом.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "SKILL.md")
PROC_EN = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                       "references", "process.md")
PROC_RU = os.path.join(ROOT, "docs", "process-ru.md")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


skill = read(SKILL)
pen = read(PROC_EN)
pru = read(PROC_RU)

# 1) заголовки Step N в SKILL.md ссылаются на process.md §N
step_heads = re.findall(r"^## Step (\d) — (.+)$", skill, re.M)
run("skill-8-step-headings", [n for n, _ in step_heads] ==
    [str(n) for n in range(1, 9)])
for n, _ in step_heads:
    pat = re.compile(rf"^## Step {n} — .*(→ process\.md §{n})", re.M)
    run(f"skill-step{n}-refs-process", bool(pat.search(skill)))

# 2) номера и пары заголовков совпадают в process.md / process-ru.md
en_heads = re.findall(r"^### Step (\d) — (.+)$", pen, re.M)
ru_heads = re.findall(r"^### Шаг (\d) — (.+)$", pru, re.M)
run("proc-en-8-steps", [n for n, _ in en_heads] == [str(n) for n in range(1, 9)])
run("proc-ru-8-steps", [n for n, _ in ru_heads] == [str(n) for n in range(1, 9)])
run("proc-numbers-match", [n for n, _ in en_heads] == [n for n, _ in ru_heads])

# 3) пакеты: порядок фиксирован
no_more = skill.find("«вопросов больше нет»")
may_i = skill.find("«Могу ли я начинать?»")
run("pack-content-order", 0 <= no_more < may_i)
run("pack-pii-before-extract",
    "--pii" in skill and "asked BEFORE extract_spec" in pen
    and pen.find("asked BEFORE extract_spec") < pen.find("### Step 5") +
    len(pen.split("### Step 5")[1]))
run("pack-map-batch", "ONE batch, then ONE re-run" in skill or
    ("ONE batch" in pen and "ONE re-run" in pen))

# 4) stop/resume и check_progress перед каждым шагом
run("skill-progress-rule", "check_progress.py" in skill and
    "before starting each step" in skill.lower())
run("skill-stop-resume", "stop signal" in skill.lower() and "resume" in skill.lower())
run("skill-progress-script-only", "ONLY by scripts" in skill)

# Step 1 is completed before project initialization; the manifest belongs to Step 3.
step1_en = pen.split("### Step 1 — Preflight", 1)[1].split("### Step 2", 1)[0]
step3_en = pen.split("### Step 3 — Samples", 1)[1].split("### Step 4", 1)[0]
step1_exit = next((line for line in step1_en.splitlines() if "| Exit |" in line), "")
step3_exit = next((line for line in step3_en.splitlines() if "| Exit |" in line), "")
run("step1-does-not-require-project-manifest",
    "settings.yaml" in step1_exit and "projects.yaml" not in step1_exit)
run("step3-requires-project-manifest-and-references",
    "projects.yaml" in step3_exit and "projects/*/references" in step3_exit)

# The description question is the first Step 2 action after the live warm-up.
step2 = skill.split("## Step 2 —", 1)[1]
warm = skill.find("FIRST LIVE CALL (warm-up)")
opening = step2.find("INITIAL DESCRIPTION PACK")
gate = step2.find("scripts/check_description.py")
run("initial-description-after-unica-warmup",
    warm >= 0 and opening >= 0 and gate > opening)
run("user-guide-describes-post-warmup-description",
    "После подтверждения готовности Unica агент запрашивает описание доработки" in pru)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
