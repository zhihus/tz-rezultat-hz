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
scripts/gates (never edited by the agent). Every successful gate that verifies
a durable on-disk step MUST append a record
`{step, verdict, artifacts[], fingerprints}`. A live/session-only gate
(connection, handshake, RAM index, control search) MUST report its verdict in
the current run but MUST NOT append a durable progress record or claim that
live readiness persists across sessions. Fingerprints are content digests
and Git-state digests only; no file contents, credentials or raw local paths
are stored.

#### Scenario: a gate succeeds
- **WHEN** a gate that verifies a durable on-disk step succeeds
- **THEN** it appends a record `{step, verdict, artifacts[]}` to
  `прогресс.json`; a live/session-only gate reports its result without
  persisting it

#### Scenario: the agent edits the state file by hand
- **WHEN** the agent attempts to edit `прогресс.json` directly
- **THEN** this is FORBIDDEN — the file is script-written only

### Requirement: check_progress.py behavior

`scripts/check_progress.py` MUST read `прогресс.json`, cross-check with
actual files on disk, and print (in Russian, human-readable) what is
done and the FIRST unfinished step with its missing entry condition;
exit code 1 if the next durable step's entry is not met, 0 if all durable
on-disk steps are recorded and verified. Exit 0 MUST NOT be interpreted as
live MCP/session/index readiness or authorization for analysis: those are
separate current-session gates. It MUST be called before starting each step
and after any stop/resume.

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

The samples pack MUST be completed once at the end of production
Step 3, after the sample set and project identity have been confirmed and
before Step 4 runs `extract_spec`. It MUST persist the selected sample set,
target document code, PII mode and template scope in canonical project state.
The PII-mode and unresolved target-code prompts MUST be moved out of the
Step 2 §2 megapack into this pack; all other §2 prompt wording/options remain
unchanged. The document code MUST come from the canonical project manifest
or an explicit user answer; a code parsed from a sample filename identifies
that reference sample only and MUST NOT be adopted as the target code.
For business-ТЗ, ask the existing PII choice (sanitize/keep). For technical-ТЗ,
do not ask; explicitly persist the current documented default `sanitize`.
Step 5 MUST consume saved values and MUST NOT repeat this pack.

#### Scenario: Step 3 samples pack completes before extraction
- **WHEN** the confirmed sample set/project is ready to be finalized at the
  end of production Step 3 and Step 4 is next
- **THEN** sample selection, target code, PII mode and template scope are
  present in project state; extraction is blocked if a mandatory value is
  unresolved

#### Scenario: business-ТЗ PII choice
- **WHEN** the selected document type is business-ТЗ
- **THEN** the PII question is asked once in Step 3 and its answer maps to
  `sanitize` or `keep` before extraction

#### Scenario: technical-ТЗ default
- **WHEN** the selected document type is technical-ТЗ
- **THEN** no PII question is asked and `sanitize` is persisted before extraction

#### Scenario: sample filename contains a code
- **WHEN** a selected sample filename contains a code-like value
- **THEN** it may be used to identify the reference sample but is not adopted
  as the target document code

#### Scenario: Step 5 consumes saved pack
- **WHEN** the agent reaches Step 5 after Step 3 pack completion
- **THEN** it uses saved values and does not ask the samples pack again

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

Persistent artifacts MUST be checked at setup and resume and MUST determine
whether the corresponding setup stages must be repeated:
`settings.yaml`, `projects.yaml`, `v8project.yaml`, `v8project.local.yaml`,
`.gitignore`, `.gitattributes`, Git repository root, HEAD, index tree and
tracked-worktree diff. File contents are represented only by SHA-256
digests; raw contents and credentials MUST NOT be copied into `прогресс.json`.

#### Scenario: resume checks persistent artifacts
- **WHEN** the agent resumes (possibly a new session)
- **THEN** it compares stored fingerprints with current fingerprints for
  settings.yaml, projects.yaml, v8project.yaml, v8project.local.yaml,
  .gitignore, .gitattributes and Git repository/index state

### Requirement: Durable progress is not a live readiness certificate

A progress record MAY attest only that the owning script gate verified its
durable on-disk artifacts at the time of the gate. It MUST NOT attest that
the current MCP connection is alive, that a server-side RAM index remains
loaded, or that a current-session control search succeeded. A persisted
record for Step 1 therefore means only that its persistent setup stages
completed; it does not authorize content questions, DESCRIPTION GATE or
analysis in a later session.

#### Scenario: progress file reports durable setup complete

- **WHEN** all persistent setup artifacts and owning script gates are complete
- **THEN** `check_progress.py` may report durable Step 1 setup complete, while
  the agent still performs live Phase A, `unica.view {}` and a control search
  before analysis

#### Scenario: a session has changed

- **WHEN** the client or MCP session changes after the progress record was written
- **THEN** the durable record remains valid only for unchanged artifacts, but
  live connection and index readiness are UNKNOWN and MUST be rechecked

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
order: (1) `check_progress.py` FIRST; (2) revalidate current-session Phase A
connection checks and any host-level checks whose inputs changed or whose
validity expired; reuse unchanged same-run durable Phase A results rather than
re-running every expensive package/library/renderer/skill probe; (3) verify the
current workspace via `unica.view {}` (workspaceRoot, source sets, expected
v8project.yaml vs actual); (4) run the control search (on a known-existing
object). Only then does it continue from the reported first unfinished step.

#### Scenario: resume with unchanged artifacts
- **WHEN** `check_progress.py` reports the next step and the persistent
  artifacts are unchanged since the last session
- **THEN** the agent follows the order (check_progress → current-session and
  invalidated Phase A checks → unica.view → control search), reuses unchanged
  durable Phase A results and continues without repeating initial setup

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

### Requirement: Persistent artifact fingerprint schema

Every successful setup gate that creates or validates persistent setup state
MUST append a versioned fingerprint snapshot to its progress record. The
snapshot MUST contain SHA-256 of the exact bytes of `settings.yaml`,
`projects.yaml`, `v8project.yaml`, `v8project.local.yaml`, `.gitignore`
and `.gitattributes`; explicit `present` or `absent` state for each file;
and Git state: SHA-256 of canonical repository-root path, `HEAD` commit,
`git write-tree` result for the index and SHA-256 of
`git diff --raw -z --no-abbrev HEAD`.

The snapshot MUST include a schema version. File hashes use raw bytes without
newline normalization. An unmerged or unreadable index is invalid, not
unchanged.

#### Scenario: successful setup gate
- **WHEN** a setup gate completes all required checks
- **THEN** the script appends the current fingerprint snapshot with the gate
  record; only digests and presence states are stored

#### Scenario: first run or legacy record
- **WHEN** no fingerprint snapshot exists, including in a legacy progress file
- **THEN** the state is `unverified`; the owning stage is revalidated and the
  agent MUST NOT assume that the artifact is unchanged

#### Scenario: optional local profile is absent
- **WHEN** `v8project.local.yaml` does not exist
- **THEN** the snapshot records `state: absent` without inventing a hash

#### Scenario: changed artifact
- **WHEN** a current digest differs from the latest successful baseline
- **THEN** check_progress reports the changed artifact and invalidates its
  owning stage; the previous baseline remains until that stage succeeds

### Requirement: Fingerprint-to-stage invalidation

A changed fingerprint MUST invalidate only dependent setup stages:
- `settings.yaml`: settings and affected Phase A checks; rerun discovery only
  when workspace/runtime selection changed;
- `projects.yaml`: project registration/selection; if selected project or
  workspace root changed, rerun discovery, v8project, Git and downstream checks;
- `v8project.yaml` or `v8project.local.yaml`: profile/workspace verification
  through `unica.view {}`, then affected Git, control-search and `unica.check`;
- `.gitignore` / `.gitattributes`: Git policy and `unica.check`;
- Git root, HEAD, index-tree or tracked-worktree-diff digest: Git readiness
  and live workspace/index confirmation.

The tracked-worktree diff digest MUST be SHA-256 of
`git diff --raw -z --no-abbrev HEAD`. This captures changed blob ids for
staged and unstaged tracked files; normal Git diff omits untracked export files,
so fingerprinting does not walk a large export tree. The six explicit setup
files above are also hashed individually.

#### Scenario: Git policy-only change
- **WHEN** only `.gitignore` or `.gitattributes` changed
- **THEN** Git policy and `unica.check` are repeated without source discovery

#### Scenario: source workspace changed
- **WHEN** selected project, v8project source sets, HEAD, index tree or tracked
  source worktree state changed
- **THEN** workspace and live index are re-confirmed before analysis
