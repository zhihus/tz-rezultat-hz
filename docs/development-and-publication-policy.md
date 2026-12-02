# Project Boundaries and Publication Policy

> **Status:** draft · **Type:** policy · **Version:** 1.0.0 · **Updated:** 2026-11-26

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

## 5. Single public repository & this repository

- The **single** public repository for `tz-rezultat-hz` is
  `https://github.com/zhihus/tz-rezultat-hz` (branch `main`); private
  repositories and mirrors are **not** used.
- `dev-репозиторий` is an **independent** development repository — **not** part
  of `tz-rezultat-hz` or any other project. It may host several products in
  development (the `tz-rezultat-hz` skill, the Nakidka Agent Harness in
  [`docs/architecture/`](architecture/)); each stays independent (§1), none is a
  dependency of another.
- The development repository has **no** remote to the public repository and is
  never pushed directly; publication runs only through the approved export
  procedure ([`PUBLISHING.md`](../PUBLISHING.md)).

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