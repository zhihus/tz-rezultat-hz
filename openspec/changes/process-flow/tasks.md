# Tasks

> Historical checked tasks preserve what was delivered at the time. In
> particular, the old Step5 samples-pack location in task 5.2 is superseded
> by the follow-up reconciliation in section 8; it is not the current target.

## 1. process.md (EN canonical)

- [x] 1.1 `references/process.md` (English narration): Steps 1–8, each
  step as a table with columns: purpose / entry condition (what must
  exist on disk) / exit condition (what file/artifact appears) / gates
  (which scripts must PASS) / question packs (if any). Step list and
  numbering MUST match SKILL.md Steps 1–8.
- [x] 1.2 Add the ordering rule to process.md: the agent MUST NOT start
  Step N+1 until the Step N exit condition is met (exit artifact on
  disk).
- [x] 1.3 Add the stop/resume procedure to process.md: on stop — finish
  the current atomic action, run `check_progress.py`, report
  current/next step, wait; on resume (possibly a new session) — run
  `check_progress.py` FIRST, continue from the reported first
  unfinished step, never from memory.

## 2. docs/process-ru.md (RU mirror)

- [x] 2.1 `docs/process-ru.md`: the SAME 8 steps, same numbering/order,
  short plain Russian phrases — what happens, what the user sees in
  chat, what the user must do (answer a question pack, confirm with
  «Да», add «финал»), which gates fire. NO script internals/paths.
- [x] 2.2 State the sync rule in both files: a change to a step = both
  files changed in one commit.

## 3. scripts/check_progress.py (TEST FIRST)

- [x] 3.1 Red tests `tests/test_check_progress.py`:
  - missing artifacts → exit 1 and the output names the first
    unfinished step with its missing entry condition (in Russian);
  - complete process → exit 0;
  - stale record vs missing file on disk → mismatch reported (record
    claims a step done but the artifact is absent on disk);
  - empty/absent `прогресс.json` → exit 1, first step is Step 1.
- [x] 3.2 `scripts/check_progress.py`: encode the step DAG (entry
  artifacts per step, Steps 1–8) as a fixed table; read
  `прогресс.json`; cross-check records against actual files on disk;
  print (Russian, human-readable) what is done + the FIRST unfinished
  step + its missing entry condition; exit 1 if the next step's entry
  is not met, 0 if process complete.

## 4. progress-record hooks into existing gates

- [x] 4.1 On success, append a record `{step, verdict, artifacts[]}` to
  `прогресс.json` (script-only writes, append-only): `lint_draft.py`,
  `check_map.py`, `check_questions.py`, and the build/extract scripts
  (`extract_spec.py` / `build_from_spec.py` / `tz_tool.py`).
- [x] 4.2 `final_gate.py`: cross-check each claimed-done step against a
  progress record in `прогресс.json`; a claimed-done step with no
  record → FAIL. Red test first (claimed-done step, no record → FAIL;
  all records present → PASS).

## 5. SKILL.md + question packs + contract tests

- [x] 5.1 SKILL.md: every Step heading references process.md; add the
  stop/resume procedure; state that `check_progress.py` is called
  before starting each step and after any stop/resume.
- [x] 5.2 SKILL.md question-pack wording: (1) content pack — before the
  §6 gate, all ledger questions issued consecutively, «вопросов больше
  нет» precedes «Могу ли я начинать?»; (2) samples pack — Step 5 before
  the first template build: samples choice, doc code, PII mode
  (sanitize/keep — asked BEFORE extract_spec), template scope (full ТЗ
  vs single element); (3) map pack — if check_map finds problems, ALL
  questions from ALL violations issued in one batch, then one re-run.
  Self-Grill rounds stay as-is (dialog rounds are exempt). After each
  answered pack the agent restates each answer in its own words grounded
  in configuration terms; inability to restate concretely = insufficient
  → follow-up question.
- [x] 5.3 Contract tests (TEST FIRST): every Step heading in SKILL.md
  references process.md; step numbers/titles match across process.md
  and process-ru.md; packs order (content before §6 gate; samples
  before first build; PII mode before extract_spec; map batch + one
  re-run); «вопросов больше нет» precedes «Могу ли я начинать?».

## 6. mirrors, sync, validate, commit

- [x] 6.1 Mirrors: `конвейер/` flat scripts mirror (`check_progress.py`
  + edited gate scripts) and `~/.agents/skills/tz-rezultat-hz/` full
  tree (process.md, check_progress.py, SKILL.md, edited gates).
- [x] 6.2 `scripts/sync_check.py` → «чисто»; full test suite green;
  `openspec validate process-flow --strict` passes; commit
  (`<type>(<scope>): <subject>` per commit-rules.md).
- [ ] Align readiness/resume with the persistent-vs-live split and the description-gate rule (check_progress first -> Phase A -> unica.view workspace check -> control search; session readiness never persisted; unchanged artifacts = no repeated setup; description pack only after full readiness).

## 7. persistent artifact fingerprints (new)

- [ ] 7.1 Define a versioned fingerprint object in `прогресс.json`:
  file presence + SHA-256 for settings.yaml, projects.yaml, v8project.yaml,
  v8project.local.yaml, .gitignore and .gitattributes; Git root identity digest,
  HEAD, `git write-tree`, SHA-256 of raw tracked-worktree diff.
- [ ] 7.2 Test present/absent optional local file, changed bytes, missing legacy
  baseline, Git root/HEAD/index/status change, unmerged index, failed gate not
  advancing baseline, and no raw contents/credentials persisted.
- [ ] 7.3 Map each changed artifact to dependent setup stages and ensure
  unchanged artifacts do not trigger discovery/config-generation/Git prep.

## 8. Follow-up reconciliation: initial setup handoff

- [ ] 8.1 Move the samples pack from production Step 5 to the end of Step 3,
  after sample-set/project confirmation and before Step 4 extract. Persist
  selected samples, target code, PII mode and template scope as project state.
- [ ] 8.2 Move only the PII-mode and unresolved target-code questions from
  Step 2 §2 to the Step 3 samples pack; preserve all other verbatim prompts.
- [ ] 8.3 Business-ТЗ uses the PII choice (sanitize/keep); technical-ТЗ
  skips the question and explicitly records the default `sanitize`.
- [ ] 8.4 Treat codes parsed from sample filenames as reference-sample codes
  only. They may locate existing reference TZ folders but MUST NOT become
  the target document code or imply that a target TZ is new.
- [ ] 8.5 Update question-pack/process contract tests for one Step3 pack,
  saved-state handoff and no Step5 duplicate.