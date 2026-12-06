# Proposal: process-flow

## Why

Live test session `TEST-SESSION-004` exposed four gaps in how the 8-step
pipeline is described and tracked:

- **(a) No resumable process.** The process exists only as SKILL.md prose
  with no explicit entry/exit artifacts per step. After a user
  interruption the agent cannot reliably resume — it has no machine-
  readable statement of "what is done, what is the first unfinished
  step, and what must exist on disk before it may start".
- **(b) No machine state.** There is no machine-written state file;
  progress lives only in the model's context, which is lost on a new
  session.
- **(c) No user-facing mirror.** The user has no readable process
  description mirroring the agent one — they cannot see what happens,
  what they must do (answer a question pack, confirm with «Да», add
  «финал»), or which gates fire.
- **(d) Question packs are not formal gates.** The three question packs
  (content, samples, map) are described in prose but are not mandatory
  gates with an explicit order and a "restate the answer" check.

Project principle: as much as possible into scripts, the agent judges
only what cannot be systematized. A resumable, auditable process is a
script-verifiable property, not a prose one.

## What Changes

- **NEW canonical process description**
  `.zcode/skills/tz-rezultat-hz/references/process.md` (English
  narration) — defines Steps 1–8, each with: purpose, entry condition
  (what must exist on disk), exit condition (what file/artifact
  appears), gates (which scripts must PASS), question packs (if any).
  Rule: the agent MUST NOT start Step N+1 until Step N exit condition
  is met. A contract test asserts every Step heading in SKILL.md
  references process.md.
- **NEW user-facing mirror** `docs/process-ru.md` in the dev project —
  the SAME 8 steps, same numbering/order, short plain Russian phrases:
  what happens, what the user sees in chat, what the user must do
  (answer a question pack, confirm with «Да», add «финал»), which gates
  fire. No script internals/paths. Sync rule: a change to a step = both
  files changed in one commit; a contract test asserts step
  numbers/titles match.
- **NEW progress state** `прогресс.json` in the work folder, written
  ONLY by scripts/gates (never edited by the agent). Each gate/script
  on success appends a record `{step, verdict, artifacts[]}`.
- **NEW script** `scripts/check_progress.py` — reads `прогресс.json`,
  cross-checks with actual files on disk, prints (in Russian,
  human-readable) what is done and the FIRST unfinished step with its
  missing entry condition; exit code 1 if the next step's entry is not
  met, 0 if process complete. It must be called: before starting each
  step, after any stop/resume; `final_gate` must cross-check each
  claimed-done step against a progress record (missing record → FAIL).
- **Stop/resume procedure** (goes into process.md + SKILL.md): on a
  user stop signal the agent finishes the current atomic action, runs
  `check_progress.py`, reports current step/next step to the user, and
  waits; on resume (possibly a NEW session, next day) the agent MUST
  run `check_progress.py` FIRST, then repeat Phase A preflight, verify
  the current workspace via `unica.view {}`, and run the control search;
  if the persistent artifacts changed since the last session, only the
  corresponding setup stages are repeated; otherwise no repeated
  discovery/config-generation/Git prep. Never from memory.
- **Persistent artifacts vs live session readiness.** Persistent
  artifacts (settings.yaml; v8project.yaml; .gitignore; .gitattributes;
  the Git repo and its necessary Git index state) are checked at resume
  and at setup and determine whether the initial setup must be repeated.
  Live session readiness (active MCP connection; RAM index; control-search
  result) is NEVER written to `прогресс.json`.
- **Description pack follows full initial setup.** The §1 description
  pack, the ТЗ content questions and DESCRIPTION GATE are allowed only
  after full readiness: index confirmation (control search on a
  known-existing object), a full successful `unica.check {}` (all pages
  green), and a control metadata read (`unica.view {at}`). Before that,
  only necessary operational questions (project root, source locations)
  are allowed.
- **Question packs as mandatory gates** — three packs, all BEFORE any
  creation: (1) content pack — before the §6 gate, all ledger
  questions issued consecutively, «вопросов больше нет» precedes
  «Могу ли я начинать?»; (2) samples pack — once at the end of production Step 3, after sample-set
  and project confirmation and before Step 4 extract: selected samples,
  target document code, PII mode and template scope; only PII/code prompts
  move from §2 to this pack. Business-ТЗ asks sanitize/keep; technical-ТЗ
  records `sanitize` without a question. (3) map pack — if check_map finds problems, ALL questions
  from ALL violations issued in one batch, then one re-run. Self-Grill
  rounds stay as-is (dialog rounds are exempt). After each answered
  pack the agent must restate each answer in its own words grounded in
  configuration terms (CLAMBER answer-in-context practice); inability to
  restate concretely = the answer is insufficient → follow-up question.
- Contract tests (TEST FIRST).

## Capabilities

### New: process-flow
A canonical, resumable, auditable description of the 8-step pipeline:
an English canonical process file with per-step entry/exit/gates/packs,
a Russian user-facing mirror, a script-only progress state
(`прогресс.json`) read by `check_progress.py`, a stop/resume procedure,
and three question packs formalized as mandatory gates. The samples pack is
  a Step 3 gate before extraction, not a Step 5 gate before template build.

## Impact

- `references/process.md` (new, EN canonical), `docs/process-ru.md`
  (new, RU mirror) — two-file mirror, one-commit sync rule.
- `scripts/check_progress.py` (new); progress-record hooks into existing
  gates (`lint_draft`, `check_map`, `check_questions`, build/extract
  scripts append records; `final_gate` cross-checks claimed-done steps).
- `SKILL.md`: Step headings reference process.md; stop/resume
  procedure; question-pack wording (order, PII-before-build, restate
  check).
- `tests/`: new contract tests + `check_progress` tests (TEST FIRST).
- Mirrors: `конвейер/` flat scripts + `~/.agents/skills/tz-rezultat-hz/`
  full tree; `sync_check` «чисто»; full suite; `openspec validate`;
  commit.

- **Artifact-change detection:** successful gates append SHA-256 fingerprints
  for persistent setup files and compact Git-state digests (repository-root
  identity digest, HEAD, index tree and SHA-256 of raw tracked-worktree diff).
  `check_progress.py` detects changed/unverified artifacts without storing file
  contents or credentials; only dependent setup stages are invalidated.
