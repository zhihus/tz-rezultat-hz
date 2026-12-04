# Design: public-repo-scope

## Context

`AGENTS.md` forbids deleting project files ("only move to `temp/`") and
requires every change to go through OpenSpec. The publication goal
conflicts with `temp/` for one class of files: the real customer
documents, which `temp/` (cleared daily) would destroy. Hence the split:
data-bearing files go to an external folder; everything else goes to
`temp/`.

## Decisions

### D1. Move, do not delete

`git rm --cached` keeps working-tree files in place and removes only the
index entry. For files whose content must leave the repository entirely
(the customer DOCX), the working-tree copy is additionally moved to
`приватная папка с материалами` before untracking.

### D2. Source repository retains `openspec/`; curated export excludes it

`openspec/` is excluded from the curated public export, but remains tracked
in the development source repository as the normative requirements and change
history. The source repository MUST keep it available for review and future
work; its `.gitignore` MUST NOT exclude `/openspec/`. The separate export
allowlist and export-history purge MUST omit `openspec/` from every published
export ref. The export restriction MUST NOT be implemented by untracking the
source specifications.

### D3. Runtime is setup-generated

`portable/python/` is restored by `setup_portable.bat|sh`
(python-build-standalone pinned release + `pip install -r
конвейер/requirements.txt`). Untracking it removes ~250 MB and all
`.exe`/`.dll`/`.pdb` blobs from git without losing functionality. This
also removes the bundled **PyMuPDF (AGPL-3.0)** from the distributed
tree — PyMuPDF becomes a pip dependency installed by the user, not
redistributed code.

### D4. Third-party bundles are prerequisites, not vendored copies

`bundle/format-agent-skill` (PolyForm Noncommercial) and
`bundle/grilling` cannot ship in an MIT repo. They become external
prerequisites documented in `README.md` / `THIRD-PARTY.md` (change
`mit-license`). `bundle/tz-1c-style` stays — it is the project's own
style layer.

### D5. `sync_check` ignores the runtime

`sync_check.py` compares the canonical skill tree against
`~/.agents/skills/tz-rezultat-hz` (structural, both directions) and
`конвейер/` (flat). A fresh clone has no `portable/python`, so without
an `IGNORE` entry the structural comparison would report it as
«отсутствует». Adding the runtime folder to `IGNORE` keeps the check
meaningful for the published tree.

## Risks

- Untracking the runtime means a fresh clone needs network once
  (`setup_portable`) — acceptable and already documented.
- Dropping `bundle/format-agent-skill` changes skill behaviour when
  format-agent is not installed; documented as a prerequisite.
- The identity rename touches `AGENTS.md`, which is the workflow source
  of truth; must be re-read after the change.
