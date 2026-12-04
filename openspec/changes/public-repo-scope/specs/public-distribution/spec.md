# Spec Delta

## ADDED Requirements

### Requirement: The public source tree has an explicit tracked scope

The canonical public source repository MUST track the product source and the
non-sensitive materials required to develop, maintain and review it. This
includes the product skill (\`.zcode/skills/tz-rezultat-hz/\`), its flat
mirror (\`конвейер/\`), product tests and docs, public reference templates,
maintainer context files, and \`openspec/\` as the normative specification
and change history.

Customer data, personal data, secrets, local runtime and workstation
artifacts MUST NOT be tracked. There is no separate GitHub export repository
or product-only allowlist for the source tree. A user-facing release package
may be a curated subset generated from a reviewed source commit.

#### Scenario: a source-only specification file is added

- **WHEN** a normative OpenSpec file is created in the source repository
- **THEN** it remains tracked and publicly reviewable on GitHub

### Requirement: Local and generated paths are ignored

The repository \`.gitignore\` MUST exclude local/generated paths, including
the approved temporary, run-result, presentation-source and setup-generated
runtime paths. It MUST NOT ignore \`/openspec/\`, \`/references/\` or
\`/конвейер/\`: these are maintained source material. Real customer samples
and user-provided private data MUST remain untracked and MUST NOT be included
in a release package.

#### Scenario: a local artifact is created

- **WHEN** a local/generated path is created in the repository
- **THEN** \`git status\` does not offer it for commit, while a new OpenSpec
  file remains trackable

### Requirement: Zero-install runtime is setup-generated, not committed

The portable runtime (\`portable/python/\` and
\`.zcode/skills/tz-rezultat-hz/portable/python/\`) MUST NOT be committed;
it MUST be reproducible by the supported setup scripts, which download the
pinned runtime and install the declared Python requirements. No binary larger
than 50 MB MUST be tracked.

#### Scenario: a clone without the runtime

- **WHEN** the repository is cloned and setup is run
- **THEN** the runtime is recreated and the pipeline runs

#### Scenario: a large binary would be committed

- **WHEN** a tracked file exceeds 50 MB
- **THEN** the repository-scope check fails

### Requirement: Third-party components under non-redistributable licenses are not vendored

The repository MUST NOT redistribute components whose licenses forbid it.
Such components MUST be documented as external prerequisites instead.

#### Scenario: a non-redistributable component is present

- **WHEN** a vendored component under a non-redistributable license is tracked
- **THEN** the repository-scope check fails and the component MUST be
  untracked and documented as an external prerequisite

### Requirement: Project identity carries no customer identifiers

Public project context files MUST identify the product as \`tz-rezultat-hz\`
and MUST NOT contain customer names, customer-specific document codes,
personal contact details or private/local machine paths. Technical references
to \`openspec/\` are allowed and expected.

#### Scenario: a context file references customer material

- **WHEN** a public context file contains a real customer identifier or
  private/local path
- **THEN** the privacy check fails and the content MUST be sanitized

### Requirement: Mirror discipline holds for the product tree

\`scripts/sync_check.py\` MUST ignore the setup-generated runtime and compare
the supported product mirrors. This mirror check does not exclude
\`openspec/\` from Git tracking or privacy checks.

#### Scenario: a clone without the runtime is checked

- **WHEN** \`sync_check.py\` runs in a clone that has no portable runtime
- **THEN** it reports the product mirrors as synchronized
