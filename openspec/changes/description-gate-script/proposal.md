# Proposal: description-gate-script

## Why

Live test session TEST-SESSION-003 (sample-workspace, 2026-11-22) showed a
process defect: the launch prompt left the доработка description as a
template placeholder; per the prompt's template branch the agent chose a
rework itself and continued without asking the analyst. Chat instructions
("ask one question if description is missing") demonstrably fail —
instructions often don't work; and neither SKILL.md Шаг 2 nor any script
currently enforces that a real доработка description exists before
research starts. Choice of доработка is the analyst's decision, not the
model's.

## What Changes

- NEW script `scripts/check_description.py` — mechanical gate before
  Шаг 2 scan: requires `описание_доработки.md` in the work-folder root.
  - file absent, or is placeholder text (markers: «впишите сюда»,
    «шаблонное», `<впишите`, `<описание`), or too short (< 200 chars)
    → print verbatim instruction and exit with code 42
    (description-only stop-and-ask; it is not a Harness restart and is not the
     same as find_config.py exit 3, which pauses for explicit project selection):
    "Задай аналитику РОВНО ОДИН вопрос «Опишите доработку, для которой
    готовим ТЗ», жди ответа, запиши его в описание_доработки.md и повтори
    скрипт. Выбор доработки — решение аналитика, не модели."
  - description present and real → print OK, exit 0.
- SKILL.md Шаг 2 п.1: scan is preceded by the script gate (run the
  script; code 42 → stop and do what it says). One-line change; no
  existing verbatim text touched.

## Capabilities

### New: description-gate
- `check_description.py` gates Шаг 2 on a real доработка description
  artifact; placeholder/absent/short → exit 42 with the verbatim
  one-question instruction; real → exit 0.

### Impact
- `scripts/check_description.py` (new, canon + mirrors конвейер/ flat +
  ~/.agents).
- `SKILL.md` Шаг 2 п.1 — one gate line.
- New test `tests/test_description_gate.py` (TEST FIRST).
- No changes to question-packs (§1–§6 verbatim intact), no changes to
  preflight/pipeline scripts.
