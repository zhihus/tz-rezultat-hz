# Spec Delta

## ADDED Requirements

### Requirement: Published tree contains only product paths

The repository MUST track only product paths: the `tz-rezultat-hz`
skill (`.zcode/skills/tz-rezultat-hz/`), its flat mirror `конвейер/`,
`tests/`, product documentation, and the context files `README.md`,
`llms.txt`, `AGENTS.md`, `commit-rules.md`. Non-product paths MUST NOT
be tracked.

#### Scenario: a non-product path is tracked

- **WHEN** `git ls-files` lists a path outside the product set (e.g.
  `archive/`, `dev-runs/`, `references/`, `tests/results/`,
  `презентации/`, `конвейer`)
- **THEN** the publication-scope check fails and the path MUST be
  untracked

### Requirement: Non-product paths are ignored

`.gitignore` MUST list every non-product path so it cannot be re-added
by accident: `/openspec/`, `/archive/`, `/dev-runs/`,
`/tests/results/`, `/презентации/`, `~$*`, `*.pptx`. Patterns MUST be
anchored to the repository root so the skill's own `references/`
folder is not affected. `references/` MUST stay tracked (synthetic
samples live there).

#### Scenario: a non-product file is created again

- **WHEN** a non-product file is created in the working tree
- **THEN** `git status` MUST NOT report it as untracked-to-commit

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
name, the customer-specific file-name pattern, or non-published
directories (`archive/`, `temp/`, `dev-runs/`, `openspec/`).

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
