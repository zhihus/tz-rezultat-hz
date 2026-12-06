# Proposal: question-packs-batching

## Why
Live session `TEST-SESSION-004` + user decision 2026-11-22: the model
issued questions one at a time, interleaved with other work (scans,
research, map fixes) instead of batching them. The user decided:
questions MUST be batched into packs at fixed points BEFORE any
creation; the agent MUST react to answers by restating them and
verifying understanding; «не найдено в конфигурации» answers MUST
prove depth (cf + cfe + caller search). The process-flow change
already defines the three pack gates at process level — this change
binds them into SKILL.md wording (the only file the model reads in
full at start) + contract-test enforcement, and adds an
absence-claim depth check to the existing question gate.

## What Changes
- SKILL.md wording (Steps 2/5/6):
  - PACKS RULE — questions to the user are issued ONLY in packs at
    three fixed points BEFORE any creation: (1) content pack before
    the §6 gate — ledger questions consecutively, «вопросов больше
    нет» precedes «Могу ли я начинать?»; (2) samples pack once at the end of production Step 3 after sample/project
    confirmation and before Step 4 extraction; (3) map pack — all questions
    from all check_map violations in one batch, then one re-run.
    One-at-a-time interleaving with other work is FORBIDDEN.
    Self-Grill rounds (§2 п.0) are EXEMPT from fixed-pack timing, but each tool
    invocation is exactly one round; one round may contain several related
    questions with separate answer fields. A later round is a new invocation
    after the current round's answers have been received and processed. A second
    narrow exception permits one-fact-at-a-time clarification questions only
    after content megapack + supplementary research (Step 2 п.3а) and before §6,
    only for concrete contradictions; work stops until the user answers.
  - RESTATE-THE-ANSWER — after each answered pack the agent MUST
    restate every answer in its own words grounded in configuration
    terms (CLAMBER answer-in-context); if it cannot restate
    concretely → the answer is insufficient → follow-up question
    (Rule 6 stop until answered).
  - MEGAPACK COMPOSITION BY DOC_TYPE (Step 2 п.3) — document type is chosen FIRST within the megapack. The PII-mode and
    unresolved target-code prompts are removed from §2 and moved to the Step3
    samples pack. PII is asked only for business-ТЗ; technical-ТЗ records the
    documented default `sanitize`. All other verbatim pack wording/options
    remain unchanged.
  - NEW-OBJECT-NAMES EXCEPTION — names/titles of NEW interface
    objects (button, command, role name) are USER-ONLY questions of
    the CONTENT pack, asked BEFORE the §6 gate (structure, not
    content); they are never invented in Step 7 (evidence: live run
    invented a button name from a section title).
- scripts/check_questions.py: DEPTH CHECK — for a USER-ONLY/DIVERGENT
  question whose recorded answer claims «не найдено в конфигурации»
  (or similar absence claim), the answer MUST cite evidence depth:
  mention of the extension (cfe) OR caller-based search (ОткрытьФорму
  / обработчики). Absence claim without depth → [ПРЕДУПРЕЖДЕНИЕ]
  «ответ поверхностный — дожать исследование» (non-blocking, printed
  in the summary). Red tests first.
- Contract tests (TEST FIRST): pack-rule wording present in SKILL.md
  (three fixed points, no interleaving, Self-Grill exempt from fixed-pack timing, one invocation per round with multiple related questions allowed, bounded
  answer-consistency clarification exception after Step 2 п.3а and before
  §6); ПДн business-only; «вопросов больше нет» precedes «Могу ли я
  начинать?» in the content-pack order.
- No new gate script: packs are enforced by SKILL.md wording +
  contract tests + the existing check_questions/final_gate machinery.

## Impact
- SKILL.md: Step 2 (megapack composition, content pack, restate,
  new-object-names), Step 3 (samples pack after sample/project confirmation), Step 6 (map pack).
- scripts/: check_questions.py (+depth WARNING, non-blocking).
- tests/: depth tests in test_check_questions.py (red first), new
  contract-test file for the SKILL.md wording.
- process-flow change: referenced, NOT duplicated (its pack gates
  stay process-level; this change binds them into SKILL.md + tests).
- references/question-packs.ru.md: relocate only the PII and unresolved target-code
  prompts from §2 to the Step3 samples pack; preserve every other prompt/options verbatim.
- Mirrors: конвейер/ flat scripts + ~/.agents/skills/tz-rezultat-hz/
  full tree; sync_check «чисто»; full suite; openspec validate;
  commit.