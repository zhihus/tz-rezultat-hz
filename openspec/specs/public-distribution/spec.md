# public-distribution Specification

## Purpose

Определить правила публичного исходного репозитория, состав публичных материалов,
защиту от публикации персональных и клиентских данных, проверки Git-истории
и подготовку пользовательских release-пакетов.

## Requirements

### Requirement: Canonical source repository and OpenSpec are public

The GitHub repository \`zhihus/tz-rezultat-hz\` MUST be the single canonical
public source repository for the project. Its pushed branches, tags, commits,
pull requests, files and history are public. \`develop\` is the active
development/integration branch; \`main\` is the release baseline.

The repository MUST retain and publish \`openspec/\`, including base
specifications, active changes and archived changes. OpenSpec is normative
project documentation, not private data or a local runtime artifact.
Agents MUST NOT move it to a private repository, omit it from public source
branches, or remove it from Git history merely because it describes
development work.

A separate GitHub development/export repository is NOT required. A
user-facing release package MAY be a curated subset of the source repository,
but that package boundary MUST NOT be confused with GitHub repository
visibility.

#### Scenario: a new OpenSpec change is created

- **WHEN** an agent creates or updates an OpenSpec proposal, design, task list
  or specification
- **THEN** the files remain tracked in \`openspec/\` and may be pushed to the
  canonical public repository under the normal branch workflow

#### Scenario: a release package omits development material

- **WHEN** a user-facing ZIP or other release package is assembled
- **THEN** it MAY omit \`openspec/\` and maintainer-only files, while the same
  files remain available in the public GitHub source repository

### Requirement: Public repository contains no personal, customer or confidential data

No tracked file, OpenSpec artifact, release package or publicly reachable
Git object MUST contain personal data, customer-identifying information,
customer documents or examples, confidential business material, credentials,
secrets, tokens, private keys, private contact details, or local machine data.

Examples MUST be synthetic and MUST NOT preserve identifying combinations
from real source material. Local absolute paths, private workspace names and
personal names or private e-mail addresses MUST NOT be published. Commit
author/committer metadata MUST NOT expose a real legal name or private e-mail;
use a non-personal project identity or a non-identifying GitHub noreply
address.

This requirement applies equally to \`openspec/\`: a specification is public
project material, not an exemption from the privacy rule.

#### Scenario: a specification contains customer information

- **WHEN** an OpenSpec file contains a real customer name, document identifier,
  personal contact detail or confidential process description
- **THEN** the material is replaced with a non-identifying synthetic example
  before the change is pushed

#### Scenario: a public ref contains personal data in history

- **WHEN** a scan finds personal or customer data in a commit reachable from
  any public branch or tag
- **THEN** publication is blocked and the exposed history is handled under
  the approved history-cleanup procedure

### Requirement: Public source repository tracks maintained project materials

The public source repository MAY contain all files required to develop,
maintain, review, test, build, document and release the product, including
product source, tests, documentation, CI configuration, agent instructions,
public templates, dependency metadata and \`openspec/\`.

The repository MUST NOT use a narrow product-only allowlist that excludes
normative development specifications or maintainer documentation from GitHub.
Every tracked file remains subject to the privacy, licensing and local-artifact
requirements in this specification.

#### Scenario: a maintainer document is added

- **WHEN** a maintainer adds a non-sensitive document needed to develop or
  verify the product
- **THEN** it MAY be tracked in the public source repository

### Requirement: Local, generated and unrelated artifacts are excluded

The repository MUST NOT track local runtime copies, temporary files,
staging directories, generated test results, local databases, backups,
machine-specific configuration, customer working material or unrelated
workstation files.

The root \`.gitignore\` MUST ignore the approved local/generated paths and
MUST NOT ignore \`/openspec/\`. Ignore patterns MUST be root-anchored when
needed so they do not hide legitimate product files in nested directories.

#### Scenario: a local artifact is created

- **WHEN** a developer creates a local runtime, temporary report or
  machine-specific file in an ignored location
- **THEN** it does not appear as a candidate for commit, while OpenSpec files
  remain trackable

### Requirement: Release packages are derived from the public source repository

A user-facing release package MUST be built from a reviewed commit or tag
of the canonical source repository. It MAY contain only the files required
to install, use and verify the product; it MAY omit \`openspec/\`, agent
instructions, internal tests and other maintainer-only material.

A release package is a distribution artifact, not a second Git repository.
It MUST NOT require a separate GitHub repository, independent source history
or manual mirroring of development commits.

#### Scenario: a release is prepared

- **WHEN** a release package is built
- **THEN** its source commit is identifiable and the package is checked for
  personal/customer data, secrets, licensing and required product files

### Requirement: Checks run before publishing a public ref

Before pushing a branch, tag or pull request update, the complete change MUST
be reviewed for personal/customer data, secrets, local artifacts and
unrelated files. The privacy gate MUST scan all tracked files, including
\`openspec/\`, and metadata of tracked documents where applicable.

The public history MUST be scanned across all published refs when preparing
the repository for public use and whenever a history rewrite or suspected
leak occurs. Release checks MUST also validate the user-facing package.

#### Scenario: a privacy finding is detected

- **WHEN** a check detects personal data, customer material, a secret or an
  unintended local artifact
- **THEN** the affected push or release is blocked until the finding is
  removed and the checks pass

### Requirement: Publication and release procedure is documented

The root \`PUBLISHING.md\` MUST describe the canonical public source repository,
the public visibility of pushed branches and history, the branch workflow,
the privacy checks, and the optional creation of a user-facing release
package. It MUST state that development-only means excluded from a release
package where appropriate, not private or excluded from GitHub.

#### Scenario: an agent prepares a push or release

- **WHEN** an agent reads \`PUBLISHING.md\`
- **THEN** it can distinguish public GitHub source publication from the
  narrower contents of a user-facing release package
