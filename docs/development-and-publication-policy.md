# Project Boundaries and Publication Policy

> **Status:** active · **Type:** policy · **Version:** 1.0.0 · **Updated:** 2026-12-03

Authoritative policy for **independent development** and **publication**.
The GitHub repository is public: every pushed branch, commit, and tracked file
is publicly accessible. The `develop` branch may contain product code plus
reviewed, non-sensitive development artifacts (tests, OpenSpec specifications,
and engineering documentation). The `main` branch is the release baseline.
A separate product release export is a curated subset and is governed by
[`PUBLISHING.md`](../PUBLISHING.md). This governance document is public in
GitHub but excluded from the product release export.

## 1. Project independence

- Each project is a self-contained, independent product: its development does
  not depend on other projects.
- Cross-project reuse is optional, not mandatory.
- Never develop one project to meet another's needs without a separate, explicit
  user decision.
- Never treat another project's content as a mandatory dependency or part of the
  current project.

## 2. Local development

- Local development may use additional untracked files, temporary artifacts,
  experiments, and test data; these must not be committed.
- Changes intended for GitHub are reviewed before push/PR. The `develop`
  branch is public and may contain only non-sensitive, intentional source and
  engineering artifacts. The `main` branch is the release baseline.

## 3. Publication composition

- Local presence of a file does **not** mean it should be published.
- GitHub receives intentional public source and engineering materials; these
  may include tests, OpenSpec specifications, and technical review records
  when they are sanitized and useful for maintaining the product.
- **Never publish:** personal data, customer data, local paths, secrets, user
  configurations, temporary files, raw session logs, private/internal reports,
  or foreign materials.
- The release export is narrower: only the curated product files listed in
  `PUBLISHING.md` are included.
- When a file's public status is unclear, keep it out of Git until its status
  is explicitly reviewed.

## 4. Publication process

- Publication is **conscious**: it happens only after checking the composition
  of the changes.
- No additional **private** GitHub repositories or mirrors are created for
  development.

## 5. Repository ownership and branches

- The **single** public repository for `tz-rezultat-hz` is
  `https://github.com/zhihus/tz-rezultat-hz`.
- `develop` is the integration/development branch; `main` is the release
  baseline. Changes reach `develop` through reviewed PRs; release changes
  reach `main` through a separately reviewed PR.
- No additional private GitHub repository or public mirror is created for
  development. Local worktrees and branches are permitted.
- Other products or experiments in the local workspace remain independent
  (§1) and must not be added to this repository unless explicitly approved.

## 6. Local vs public — the dividing line

| Local-only (never commit) | Public GitHub `develop` | Product release export |
|---|---|---|
| Temporary files, raw session data, customer samples | Product source and sanitized engineering artifacts | Curated product files |
| Secrets, credentials, local configuration | Tests, reviewed OpenSpec, engineering docs | No development governance or internal test suite |
| Personal/customer data, absolute local paths | No PII, secrets, or customer data | No PII, secrets, or local paths |
| Runtime caches, `temp/`, `.manifest/`, `.todoing/` | Intentional tracked source files only | Only allowlisted export paths |

A file in a public GitHub branch is public regardless of its label. The
release-export allowlist and checks in [`PUBLISHING.md`](../PUBLISHING.md)
control only the product package, not GitHub branch visibility.