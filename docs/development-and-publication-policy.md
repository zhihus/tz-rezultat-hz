# Project Boundaries and Publication Policy

> **Status:** draft · **Type:** policy · **Version:** 1.0.0 · **Updated:** 2026-11-26

Authoritative policy for **independent development** and **publication** in this
workspace. It separates *local development* (unrestricted) from the *public
product composition* (a distilled subset). The specific publication procedure
for `tz-rezultat-hz` lives in [`PUBLISHING.md`](../PUBLISHING.md); this document
is the policy that procedure implements. This is a dev-only governance document,
**not** part of the public export.

## 1. Project independence

- Each project is a self-contained, independent product: its development does
  not depend on other projects.
- Cross-project reuse is optional, not mandatory.
- Never develop one project to meet another's needs without a separate, explicit
  user decision.
- Never treat another project's content as a mandatory dependency or part of the
  current project.

## 2. Local development

- Local development is unrestricted: any branches, files, directories, tools,
  experiments, test data, and documentation.
- Development may proceed in several local branches; before publication the
  selected changes integrate into **one** public branch.

## 3. Publication composition

- Local presence of a file does **not** mean it should be published.
- GitHub receives only the **distilled product**: code, documentation, and
  resources directly required for its use.
- **Never published:** personal data, customer data, local paths, secrets, user
  configurations, temporary files, internal reports, foreign materials.
- When a file's public status is unclear, it stays **local** until the user
  decides.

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

| Local (dev) | Public (product) |
|---|---|
| Any branch, file, tool, experiment, test data | Only the distilled product |
| OpenSpec, internal tests, dev docs | Code, docs, resources needed for use |
| Customer data, personal data, local paths | No PII, no secrets, no local paths |
| `конвейер/`, `portable/`, `temp/`, `openspec/` | The curated export subset |

A file is public **only** if it is directly required for the product's use and
passes the publication checks ([`PUBLISHING.md`](../PUBLISHING.md) §6);
everything else stays local.