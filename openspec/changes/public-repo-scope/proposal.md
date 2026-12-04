# Proposal: public-repo-scope

## Why

The repository must be safe for public, online development. The review found
content that does not belong in a public source repository:

- Real customer ТЗ documents and related working materials.
- A large setup-generated Python runtime committed to Git.
- Third-party components whose licenses do not permit redistribution.
- Sibling skills and workstation commands unrelated to this product.
- Generated test output, temporary files, duplicate files and application
  lock files.

The solution is not to hide development work or maintain a second GitHub
repository. The canonical repository \`zhihus/tz-rezultat-hz\` is public and
must contain the product source plus the non-sensitive materials needed to
develop, review and maintain it, including the normative \`openspec/\` history.
Personal/customer data and local artifacts are excluded by content and
path-based controls.

A user-facing release package may be narrower than the source repository,
but it is a generated distribution artifact, not a separate source repository.

## What Changes

- Define the tracked scope of the single public source repository.
- Keep the product skill, its flat mirror, product tests and documentation,
  public templates, maintainer instructions and \`openspec/\` tracked.
- Remove or untrack real customer documents, local runtime copies, temporary
  and generated files, unrelated workstation components and dependencies
  that cannot be redistributed under the project license.
- Keep \`.gitignore\` focused on local/generated artifacts. It MUST NOT ignore
  \`/openspec/\`, \`/references/\` or \`/конвейер/\`.
- Keep \`.gitattributes\` rules for text normalization and binary document
  formats.
- Remove customer identifiers and private/local paths from public context
  files. Technical references to \`openspec/\` are allowed and expected.
- Keep only product documentation and non-sensitive public examples.
- Keep the runtime setup-generated and reproducible rather than committed.

The content of \`openspec/\` is public. It is not excluded from GitHub by a
release-package allowlist. A user-facing release package may omit it without
changing source-repository visibility.

## Capabilities

### Modified: public-distribution

The canonical public repository tracks product and maintainer material,
including OpenSpec. Customer/personal data, secrets, local runtime and
workstation artifacts remain prohibited. A release package may contain a
smaller product-only subset derived from a reviewed source commit.

## Impact

- \`.gitignore\`, \`.gitattributes\`, \`AGENTS.md\`, \`llms.txt\`, \`README.md\`
  and product documentation.
- Product skill files, mirrors, tests and dependency bundles.
- OpenSpec base policy and active change artifacts describing repository
  scope, privacy and history cleanup.

Only non-sensitive project material is retained in public GitHub. Actual
customer documents, identifiers, local settings and private working files
remain outside the repository.
