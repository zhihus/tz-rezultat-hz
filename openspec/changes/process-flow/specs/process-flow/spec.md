# Spec Delta

## ADDED Requirements

### Requirement: Canonical process description (process.md)

`references/process.md` (English narration) MUST define Steps 1–8, each
step carrying: purpose, entry condition (what must exist on disk), exit
condition (what file/artifact appears), gates (which scripts must PASS),
and question packs (if any). A contract test MUST assert that every
Step heading in SKILL.md references process.md.

#### Scenario: SKILL.md step heading lacks the process.md reference
- **WHEN** a Step heading in SKILL.md does not reference process.md
- **THEN** the contract test fails

### Requirement: Step ordering rule

The agent MUST NOT start Step N+1 until the Step N exit condition is
met (the Step N exit artifact exists on disk).

#### Scenario: agent about to start the next step
- **WHEN** the agent is about to start Step N+1
- **THEN** it MUST verify the Step N exit condition is met; if not, it
  MUST NOT proceed to Step N+1

### Requirement: User-facing mirror (docs/process-ru.md)

`docs/process-ru.md` MUST mirror the SAME 8 steps with the same
numbering and order, in short plain Russian phrases: what happens, what
the user sees in chat, what the user must do (answer a question pack,
confirm with «Да», add «финал»), and which gates fire. It MUST NOT
contain script internals or paths. A change to a step MUST change both
`process.md` and `process-ru.md` in one commit; a contract test MUST
assert that step numbers/titles match across the two files.

#### Scenario: a step is changed
- **WHEN** a step is changed in `process.md`
- **THEN** the corresponding step in `process-ru.md` MUST be changed in
  the same commit

#### Scenario: step numbers/titles diverge
- **WHEN** the step numbers or titles in `process.md` and
  `process-ru.md` do not match
- **THEN** the contract test fails

### Requirement: Progress state file (script-only writes)

`прогресс.json` in the work folder MUST be written ONLY by
scripts/gates (never edited by the agent). Each gate/script MUST append
a record `{step, verdict, artifacts[]}` on success.

#### Scenario: a gate succeeds
- **WHEN** a gate/script succeeds
- **THEN** it appends a record `{step, verdict, artifacts[]}` to
  `прогресс.json`

#### Scenario: the agent edits the state file by hand
- **WHEN** the agent attempts to edit `прогресс.json` directly
- **THEN** this is FORBIDDEN — the file is script-written only

### Requirement: check_progress.py behavior

`scripts/check_progress.py` MUST read `прогресс.json`, cross-check with
actual files on disk, and print (in Russian, human-readable) what is
done and the FIRST unfinished step with its missing entry condition;
exit code 1 if the next step's entry is not met, 0 if process complete.
It MUST be called before starting each step and after any stop/resume.

#### Scenario: the next step's entry is not met
- **WHEN** the next step's entry condition is not met on disk
- **THEN** `check_progress.py` exits 1 and names the first unfinished
  step with its missing entry condition

#### Scenario: the process is complete
- **WHEN** all steps' exit conditions are met and recorded
- **THEN** `check_progress.py` exits 0

#### Scenario: a record claims a step done but the artifact is absent
- **WHEN** a progress record claims a step done but its artifact is
  missing on disk
- **THEN** `check_progress.py` reports the mismatch

### Requirement: Stop/resume procedure

On a user stop signal the agent MUST finish the current atomic action,
run `check_progress.py`, report the current step and next step to the
user, and wait. On resume (possibly a NEW session, next day) the agent
MUST run `check_progress.py` FIRST and continue from the reported first
unfinished step, never from memory.

#### Scenario: user stop signal
- **WHEN** the user sends a stop signal
- **THEN** the agent finishes the current atomic action, runs
  `check_progress.py`, reports the current and next step to the user,
  and waits

#### Scenario: resume in a new session
- **WHEN** the agent resumes in a new session (possibly next day)
- **THEN** it MUST run `check_progress.py` FIRST and continue from the
  reported first unfinished step, never from memory

### Requirement: Description pack follows full initial setup

The initial description pack (§1), the ТЗ content questions and DESCRIPTION
GATE MUST be allowed only after full initial readiness: (a) index
confirmation (control search on a known-existing object), (b) a full
successful `unica.check {}` (all pages green), (c) a control metadata read
(`unica.view {at}`). Before that point only necessary operational questions
(project root, source locations) are allowed.

#### Scenario: description questions before readiness
- **WHEN** the initial setup is not yet complete (no index confirmation /
  no green `unica.check` / no control metadata read)
- **THEN** the only allowed questions are operational ones (project root,
  source locations); no §1/content/DESCRIPTION GATE question may be asked

### Requirement: Content pack gate

The content pack MUST be a mandatory gate BEFORE any creation: before
the §6 gate, all ledger questions MUST be issued consecutively, and
«вопросов больше нет» MUST precede «Могу ли я начинать?».

#### Scenario: content pack order before the §6 gate
- **WHEN** the agent is about to pass the §6 gate
- **THEN** all ledger questions have been issued consecutively and
  «вопросов больше нет» precedes «Могу ли я начинать?»

### Requirement: Samples pack gate

The samples pack MUST be a mandatory gate at Step 5 BEFORE the first
template build: samples choice, doc code, PII mode (sanitize/keep —
MUST be asked BEFORE extract_spec), and template scope (full ТЗ vs
single element).

#### Scenario: first template build
- **WHEN** the agent is about to build the template for the first time
  (Step 5)
- **THEN** the samples pack (samples choice, doc code, PII mode,
  template scope) MUST have been answered, and PII mode MUST have been
  asked BEFORE extract_spec

### Requirement: Map pack gate

The map pack MUST be a mandatory gate: if check_map finds problems,
ALL questions from ALL violations MUST be issued in one batch, then
one re-run.

#### Scenario: check_map finds problems
- **WHEN** check_map finds problems
- **THEN** ALL questions from ALL violations MUST be issued in one
  batch, then one re-run

### Requirement: Restate-the-answer check

After each answered pack the agent MUST restate each answer in its own
words grounded in configuration terms (CLAMBER answer-in-context
practice); inability to restate concretely = the answer is insufficient
→ follow-up question. Self-Grill rounds stay as-is (dialog rounds are
exempt).

#### Scenario: an answer cannot be restated
- **WHEN** after an answered pack the agent cannot restate an answer
  concretely in configuration terms
- **THEN** the answer is insufficient → a follow-up question is asked

### Requirement: final_gate ↔ progress cross-check

`final_gate` MUST cross-check each claimed-done step against a progress
record in `прогресс.json`; a claimed-done step with no progress record
MUST FAIL.

#### Scenario: a claimed-done step has no record
- **WHEN** a step is claimed done but has no record in `прогресс.json`
- **THEN** `final_gate` fails (missing record)

#### Scenario: all claimed-done steps have records
- **WHEN** every claimed-done step has a matching progress record
- **THEN** the cross-check passes
### Requirement: Persistent artifacts checked at resume and setup

Persistent artifacts MUST be checked at resume (and at setup) and MUST
determine whether the initial setup must be repeated: settings.yaml;
v8project.yaml; .gitignore; .gitattributes; the Git repo and its necessary
Git index state.

#### Scenario: resume checks persistent artifacts
- **WHEN** the agent resumes (possibly a new session)
- **THEN** it verifies the persistent artifacts (settings.yaml, v8project.yaml,
  .gitignore, .gitattributes, Git repo + necessary Git index state)

### Requirement: Live session readiness is never persisted

Live session readiness MUST NOT be written to `прогресс.json` or persisted
as a record: the active MCP connection; the RAM index; the control-search
result. `прогресс.json` records on-disk process state only; readiness is a
live confirmation by the agent in the current session (one `unica.view {}`
+ control search), never read back from `прогресс.json`.

#### Scenario: index readiness is checked
- **WHEN** the agent confirms the Unica index (control search on a
  known object)
- **THEN** no persistent progress record is written for it; the readiness
  is reported live in the session, not persisted

### Requirement: Resume follows the ordered check set

On resume in a NEW session (possibly next day) the agent MUST follow, in
order: (1) `check_progress.py` FIRST; (2) repeat Phase A preflight; (3)
verify the current workspace via `unica.view {}` (workspaceRoot, source
sets, expected v8project.yaml vs actual); (4) run the control search
(on a known-existing object). Only then does it continue from the reported
first unfinished step.

#### Scenario: resume with unchanged artifacts
- **WHEN** `check_progress.py` reports the next step and the persistent
  artifacts are unchanged since the last session
- **THEN** the agent follows the order (check_progress → Phase A →
  unica.view → control search) and continues without repeating the
  initial setup

### Requirement: Resume repeats only changed setup stages
If any persistent artifact changed since the last session, the agent MUST repeat only the corresponding setup stages, then re-confirm workspace + index. If all persistent artifacts are unchanged, no discovery/config-generation/Git prep is repeated. A broken live session or unready index returns the agent to the initial setup (or the owning phase), never continues by memory.

#### Scenario: resume with changed persistent artifacts
- **WHEN** any persistent artifact changed since the last session
- **THEN** the agent repeats only the corresponding setup stages, then
  re-confirms workspace + index

#### Scenario: resume with a real session break
- **WHEN** the live session is broken or the index is not ready after
  confirmation
- **THEN** the agent returns to the initial setup (or to the owning
  phase), never continues by memory
