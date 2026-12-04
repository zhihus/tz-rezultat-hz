# Spec Delta

## ADDED Requirements

### Requirement: Step artifacts follow the project lifecycle

Step 1 MUST require settings.yaml and MUST NOT require the project manifest. Step 3 MUST require both the work-folder projects.yaml manifest and at least one projects/*/references directory. Each configured artifact pattern for a step is a required group.

#### Scenario: new project has not yet been initialized
- **WHEN** Step 1 and Step 2 are complete but projects.yaml and projects/*/references do not yet exist
- **THEN** check_progress.py MUST report Step 3 as the first unfinished step, not Step 1

#### Scenario: unrelated project YAML must not replace settings
- **WHEN** a YAML file exists under projects/ but settings.yaml is absent
- **THEN** check_progress.py MUST report Step 1 as unfinished

#### Scenario: Step 3 is only partially initialized
- **WHEN** the project references directory exists but the root projects.yaml manifest is absent (or vice versa)
- **THEN** check_progress.py MUST report Step 3 as unfinished and identify the missing artifact group

### Requirement: Business document type is read from the canonical manifest

Business-TZ detection MUST read the work-folder projects.yaml manifest (and the supported projects/projects.yaml fallback), not YAML files under projects/*.

#### Scenario: business document type
- **WHEN** the canonical manifest declares doc_type: бизнес-ТЗ
- **THEN** Step 6 is skipped without requiring obj-map.json or a Step 6 progress record

### Requirement: Description pack follows full initial setup
The initial description pack (§1), the ТЗ content questions and DESCRIPTION GATE MUST be asked only after full initial readiness: (a) index confirmation (control search on a known-existing object), (b) a full successful `unica.check {}` (all pages green), (c) a control metadata read (`unica.view {at}` on a metadata object). Before that point only operational questions (project root, source locations) are allowed.

#### Scenario: description pack after full readiness
- **WHEN** the index is confirmed (control search returned a known-existing symbol), `unica.check {}` is green on all pages, and a control metadata read has completed
- **THEN** the agent asks the §1 description question and then runs DESCRIPTION GATE

#### Scenario: operational questions before readiness
- **WHEN** the initial setup is not yet complete (no index confirmation / no green unica.check / no control metadata read)
- **THEN** the only allowed questions are operational ones (project root, source locations); no §1/content/DESCRIPTION GATE question may be asked

### Requirement: Persistent artifacts are checked at resume and setup

Persistent artifacts MUST be checked at setup and resume: `settings.yaml`,
`projects.yaml`, `v8project.yaml`, `v8project.local.yaml`, `.gitignore`,
`.gitattributes`, Git repository root, HEAD, Git index tree and tracked-worktree
diff, plus a source-inventory fingerprint for every file admitted to the Unica
source sets. The source inventory MUST include tracked, untracked and Git-ignored
files that Unica can index. Each successful owning gate for a durable on-disk
artifact appends a versioned fingerprint snapshot containing file presence,
SHA-256 and Git/source-inventory digests only. Session-only gates (MCP connection, handshake, RAM-index
readiness and control search) MUST NOT write a fingerprint or readiness record.
Raw contents, credentials and raw local paths MUST NOT be stored.

#### Scenario: resume checks persistent artifacts
- **WHEN** the agent resumes
- **THEN** it compares current fingerprints for settings.yaml, projects.yaml,
  v8project.yaml, v8project.local.yaml, .gitignore, .gitattributes and Git state

### Requirement: Progress completion is separate from session readiness

A completed durable progress record MUST NOT be presented as proof that the
current MCP session, application connection, in-memory index or any other
process-local service is available. The agent MUST re-establish all required
live service checks in the current session before using those services or
opening an analysis gate.

#### Scenario: resume after session replacement

- **WHEN** `check_progress.py` reports all durable artifacts complete after a
  new client or MCP session has started
- **THEN** the agent reports durable setup complete but repeats current-session
  service checks and Unica control search before analysis

### Requirement: Live session readiness is never persisted

Live session readiness MUST NOT be written to прогресс.json or persisted as a record: the active MCP connection; the RAM index; the control-search result. прогресс.json records on-disk process state only; readiness is a live confirmation by the agent in the current session (one `unica.view {}` + control search), never read back from прогресс.json.

#### Scenario: check_progress does not claim index readiness
- **WHEN** check_progress.py reports the first unfinished step
- **THEN** no record or verdict claims index readiness; readiness is confirmed live by the agent in the current session

### Requirement: Resume follows the ordered check set

On resume (possibly a NEW session), the agent MUST follow the order: (1) run check_progress.py FIRST; (2) revalidate current-session Phase A connection checks and any Phase A checks with changed inputs or expired validity; reuse unchanged same-run durable Phase A results instead of rerunning all expensive package/library/renderer/skill probes; (3) verify the current workspace via `unica.view {}` (workspaceRoot, source sets, expected v8project.yaml vs actual); (4) run the control search (on a known-existing object). Only then does it continue from the reported first unfinished step.

#### Scenario: resume with unchanged artifacts
- **WHEN** the persistent artifacts are unchanged and the next step is reported
- **THEN** the agent follows the resume order (check_progress → current-session and invalidated Phase A checks → unica.view → control search), reuses unchanged same-run durable Phase A results and continues without repeating discovery/config-generation/Git prep

### Requirement: Resume repeats only changed setup stages
If any persistent artifact changed since the last session, the agent MUST repeat only the corresponding setup stages, then re-confirm workspace + index. If all persistent artifacts are unchanged, no discovery/config-generation/Git prep is repeated. A broken live session or unready index returns the agent to the initial setup (or the owning phase), never continues by memory.

#### Scenario: resume with changed persistent artifacts
- **WHEN** any persistent artifact changed since the last session
- **THEN** the agent repeats only the corresponding setup stages (e.g. re-detection/config-generation/Git prep for the changed artifact), then re-confirms workspace + index

#### Scenario: persistent artifacts unchanged
- **WHEN** the persistent artifacts are unchanged since the last session
- **THEN** no repeated discovery/config-generation/Git prep occurs

#### Scenario: resume with a session break
- **WHEN** the live session is broken or the index is not ready after confirmation
- **THEN** the agent returns to the initial setup, never continues by memory

### Requirement: Fingerprints are content digests, not copies

The fingerprint schema MUST be versioned and MUST record, for each persistent
file, `state: present|absent` and SHA-256 of exact raw bytes when present.
It MUST also record SHA-256 of canonical Git root identity, HEAD,
`git write-tree` index tree, and SHA-256 of tracked-worktree diff from
`git diff --raw -z --no-abbrev HEAD`. This Git digest covers tracked changes;
it MUST NOT be treated as the source-tree freshness fingerprint by itself.

A separate `source_inventory_sha256` MUST be computed from the complete
Unica index input inventory: every regular file under the selected source-set
roots that the current Unica indexer would admit, whether tracked, untracked
or Git-ignored. The deterministic inventory MUST include each file's
normalized path relative to its source-set root, entry type, byte size and
SHA-256 of exact contents; records are sorted before hashing. The digest
input MUST also include source-set identities/roots, the `v8project.yaml`
source-set declarations, applicable include/exclude rules and the indexer
build identity. It MUST detect additions, removals, renames and content
changes, including an untracked BSL file.

Only the resulting digest is stored; raw contents, full path lists,
credentials and raw machine-local paths MUST NOT be written to
`прогресс.json`. The inventory MUST NOT walk unrelated exports or folders
outside selected Unica source-set roots. If the complete inventory cannot
be determined or hashed, source/index freshness is INCOMPLETE and a previous
index baseline MUST NOT be reused.

The file identifiers are `settings.yaml`, `projects.yaml`,
`v8project.yaml`, `v8project.local.yaml`, `.gitignore` and
`.gitattributes`. Absence of `v8project.local.yaml` is a valid explicit
state. Missing fingerprint baseline (including legacy records) means
`unverified`, never `unchanged`.

#### Scenario: an untracked BSL file is added

- **WHEN** a new BSL file appears under an admitted source set and is visible to Unica, but is not staged or tracked by Git
- **THEN** `source_inventory_sha256` changes and the previous index baseline is invalidated

#### Scenario: untracked file outside source sets

- **WHEN** a file is created outside all selected Unica source-set roots
- **THEN** it does not change `source_inventory_sha256`

### Requirement: Changed artifacts invalidate dependent stages only

The agent MUST repeat only stages dependent on a changed artifact:
settings changes invalidate settings and affected Phase A checks; projects.yaml
changes invalidate project selection and trigger full discovery only when the
selected project/workspace changes; v8project.yaml or v8project.local.yaml
changes invalidate profile/workspace verification and affected Git/search/check
stages; .gitignore/.gitattributes changes invalidate Git policy and
`unica.check`; Git HEAD/index/tracked-worktree-diff changes invalidate Git readiness
and live workspace/index confirmation.

#### Scenario: Git policy-only change
- **WHEN** only .gitignore or .gitattributes changed
- **THEN** Git policy and unica.check are repeated without source rediscovery

#### Scenario: resume has changed source state
- **WHEN** selected project, v8project source sets, Git HEAD, index tree or
  tracked source worktree state changed
- **THEN** workspace and live index are re-confirmed before analysis
