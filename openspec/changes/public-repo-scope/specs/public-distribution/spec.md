# Spec Delta

## ADDED Requirements

### Requirement: Development source tree has an explicit tracked scope

The development source repository MUST track the product source and the
materials required to maintain it: the `tz-rezultat-hz` skill
(`.zcode/skills/tz-rezultat-hz/`), its flat mirror `конвейер/`, product
`tests/` (excluding generated results and local data), product docs,
public reference templates, development context files `README.md`,
`llms.txt`, `AGENTS.md`, `commit-rules.md`, and `openspec/` as the
normative specification and change history. Customer data, personal data,
secrets, local runtime and workstation artifacts MUST NOT be tracked.
This source-tree scope does not change the separate allowlist for the
published export in `openspec/specs/public-distribution/spec.md`.

#### Scenario: a source-only specification file is added

- **WHEN** a normative OpenSpec file is created in the development source tree
- **THEN** it remains trackable in the source repository and is not treated as
  an exportable runtime artifact

### Requirement: Local and generated paths are ignored

The development repository `.gitignore` MUST exclude local/generated paths:
`/archive/`, `/dev-runs/`, `/tests/results/`, `/презентации/`,
`/temp/`, `~$*`, `*.pptx` and setup-generated runtime paths. It MUST
NOT ignore `/openspec/`, `/references/` or `/конвейер/`: these are source
specifications, public templates and product mirror files. User-provided
sample files in `references/business/` MUST remain untracked and MUST NOT
be included in the public export. Export rules remain separately enforced.

#### Scenario: a local artifact is created

- **WHEN** a local/generated path is created in the development repository
- **THEN** `git status` does not offer it for commit, while a new OpenSpec
  file remains trackable

### Requirement: Zero-install runtime is setup-generated, not committed

The portable runtime (`portable/python/` and
`.zcode/skills/tz-rezultat-hz/portable/python/`) MUST NOT be committed;
it MUST be reproducible by `setup_portable.bat|sh`, which downloads
python-build-standalone and installs `конвейер/requirements.txt`. No
binary larger than 50 MB MUST be tracked.

#### Scenario: a clone without the runtime

- **WHEN** the repository is cloned and `setup_portable` is run
- **THEN** the runtime is recreated and the pipeline runs

#### Scenario: a large binary would be committed

- **WHEN** a tracked file exceeds 50 MB
- **THEN** the publication-scope check fails

### Requirement: Third-party components under non-free licenses are not redistributed

The repository MUST NOT redistribute components whose licenses forbid
it: `bundle/format-agent-skill` (PolyForm Noncommercial 1.0.0),
`bundle/grilling` (third-party), and any AGPL runtime (PyMuPDF). Such
components MUST be documented as external prerequisites instead.

#### Scenario: a non-redistributable component is present

- **WHEN** a vendored component under a non-free license is tracked
- **THEN** the publication-scope check fails and the component MUST be
  untracked and documented as a prerequisite

### Requirement: Project identity carries no customer identifiers

The project MUST be identified as `tz-rezultat-hz`. `AGENTS.md`,
`llms.txt`, and `README.md` MUST NOT reference the customer project
name, the customer-specific file-name pattern, or private/local
paths (`archive/`, `temp/`, `dev-runs/`). Public technical references
to `openspec/` are allowed in the development source repository.

#### Scenario: a context file references the customer project

- **WHEN** a context file contains the customer project name or a
  non-published directory
- **THEN** the publication-scope check fails

### Requirement: Mirror discipline holds for the published tree

`scripts/sync_check.py` MUST ignore the setup-generated runtime so that
a clone without `portable/python` still reports «чисто» for both
mirrors (`конвейер/`, `~/.agents/skills/tz-rezultat-hz`).

#### Scenario: a clone without the runtime is checked

- **WHEN** `sync_check.py` runs in a clone that has no
  `portable/python`
- **THEN** it MUST print «чисто» (the runtime is ignored)
