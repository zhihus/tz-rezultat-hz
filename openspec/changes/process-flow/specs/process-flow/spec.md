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
### Requirement: Index readiness is not a progress record

RAM-index readiness (Unica session + control search result) MUST NOT be
written to `прогресс.json` as a persistent result. Persistent records
(settings.yaml, manifest, references, etc.) describe the on-disk process
state only; index readiness is a live-session confirmation made by the
agent. `прогресс.json` MUST NOT claim index readiness as a done step.

#### Scenario: index readiness is checked
- **WHEN** the agent confirms the Unica index (control search on a
  known object)
- **THEN** no persistent progress record is written for it; the readiness
  is reported live in the session, not persisted

### Requirement: Resume in a new session confirms session and index

On resume in a NEW session (possibly next day) the agent MUST run
`check_progress.py` FIRST, then confirm the live Unica session (one live
`unica.view {}`) and the index readiness (control search on a
known-existing object) BEFORE continuing from the reported first
unfinished step. If all persistent artifacts and the process state are
unchanged since the last session, the agent MUST NOT repeat the initial
setup (no re-detection, no re-Git, no re-creation of v8project.yaml).

#### Scenario: resume with unchanged artifacts
- **WHEN** `check_progress.py` reports the next step and the artifacts
  are unchanged since the last session
- **THEN** the agent confirms the live session + index (one
  `unica.view {}` + control search) and continues without repeating
  the initial setup

#### Scenario: resume with a real session break
- **WHEN** the live session is broken or the index is not ready after
  confirmation
- **THEN** the agent returns to the initial setup (or to the owning
  phase), never continues by memory
