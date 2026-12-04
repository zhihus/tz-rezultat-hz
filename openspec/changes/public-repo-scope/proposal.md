# Proposal: public-repo-scope

## Why

The repository is not publishable as-is. An audit (2026-11-24) found:

- **Confidential data in the tree**: 8 real customer ТЗ DOCX under
  `references/business-tz/` and `references/tech-tz/`, plus a talk
  deck and talk-prep notes — none of which belong in a public repo.
- **A 250 MB runtime committed to git**: a full portable CPython tree
  (4291 files, `.exe`/`.dll`/`.pdb`) under
  `.zcode/skills/tz-rezultat-hz/portable/python/`. The project's own
  `portable/README.md:43` states this folder "в git не коммитится" and
  is restored by `setup_portable.bat|sh`, which downloads
  python-build-standalone and runs `pip install -r конвейер/requirements.txt`.
  The committed copy is therefore a defect, not a design choice.
- **License-incompatible vendored components**: `bundle/format-agent-skill`
  is under **PolyForm Noncommercial 1.0.0** and `bundle/grilling` is a
  third-party skill; neither can be redistributed under the project's
  intended MIT license.
- **Sibling, non-product skills** committed under `.zcode/skills/`
  (`format-agent-skill`, `docx-template`, `openspec-*`,
  `perfectly-replicate-writing-skills-ru`, top-level `tz-1c-style`) and
  `.zcode/commands/opsx/` — they are dependencies of the author's
  workstation, not of this project.
- **Generated junk**: `tests/results/run-*.md` (63 files), tracked
  `temp/*` files, the accidental duplicate `конвейer` (Latin "e",
  byte-identical to `конвейер/init_project.py`), and a stray Word lock
  file `презентации/~$final9.pptx` (`.gitignore` only covers
  `~$*.docx`).

Goal: define an explicit, enforced **development-source scope** — the source
repository tracks the product skill, its flat mirror `конвейер/`, product
tests/docs, development context files and the normative `openspec/` history.
This source-tree scope is distinct from the curated public-export allowlist;
export-only rules remain governed by the base `public-distribution` spec.

## What Changes

- **Publication scope is declared and enforced**: non-product paths are
  removed from the index (files are moved, never deleted — `AGENTS.md`)
  and added to `.gitignore`.
- **Untracked from the index** (moved out of the repo where they carry
  data): `portable/python/` (skill), `archive/`, `dev-runs/`, tracked
  `temp/*`, `tests/results/`, `презентации/`, `подготовка ко встрече.md`,
  `references/business-tz/` + `references/tech-tz/` (moved to an
  external folder), `конвейer`, sibling skills under `.zcode/skills/`,
  `.zcode/commands/opsx/`, and `bundle/format-agent-skill` +
  `bundle/grilling`.
- **`.gitignore`** gains `/archive/`, `/dev-runs/`,
  `/tests/results/`, `/презентации/`, `~$*`, `*.pptx`. `references/`
  is NOT ignored: the real samples are removed, but the path stays
  tracked because change `synthetic-samples` repopulates it with
  synthetic samples; real-data leakage is prevented by a content gate
  (change `sanitize-identifiers`).
- **`.gitattributes`** (new): `* text=auto`, LF for scripts, `binary`
  for `*.docx`/`*.pptx`.
- **Identity rename**: project references `dev-репозиторий` →
  `tz-rezultat-hz` in `AGENTS.md`, `llms.txt`, `README.md`; drop
  mentions of private/local paths `archive/`, `temp/`, `dev-runs/`, the two
  installs, and the customer-specific file-name pattern. Public references
  to the normative source directory `openspec/` are permitted.
- **`docs/` pruned** to product documentation only; project-specific
  sample studies are moved out.
- **`sync_check.py` ignores the setup-generated runtime** so a clone
  without `portable/python` passes.

Sequencing note: `openspec/` remains tracked in the development source
repository so active and archived specifications remain auditable. It is
excluded from the separate public-export tree by the base
`public-distribution` allowlist; it is NOT removed from the source index by
`purge-git-history`.

## Capabilities

### New: public-distribution

An explicit publication scope for the repository: only product paths
are tracked; non-product paths are untracked and ignored; the
zero-install runtime is setup-generated rather than committed;
third-party components under non-free licenses are not redistributed;
the project identity carries no customer or personal identifiers.

## Impact

- `.gitignore`, `.gitattributes` (new), `AGENTS.md`, `llms.txt`,
  `README.md`, `docs/`.
- `.zcode/skills/` (siblings removed), `.zcode/skills/tz-rezultat-hz/bundle/`
  (third-party bundles removed), `.zcode/commands/` (removed).
- `.zcode/skills/tz-rezultat-hz/scripts/sync_check.py` (IGNORE gains
  the runtime folder) — a skill-file change, so both mirrors
  (`конвейер/`, `~/.agents/skills/tz-rezultat-hz`) are updated in the
  same commit and `sync_check` must print «чисто».
- Index only: working-tree files are moved, not deleted.
