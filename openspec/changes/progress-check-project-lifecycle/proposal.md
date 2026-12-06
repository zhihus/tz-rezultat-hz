# Proposal: Align progress artifacts with project lifecycle

## Problem

The progress checker treats every pattern in a step's artifact list as an alternative, although the process needs required artifact groups. Step 1 also carries a project-manifest pattern even though a new project is created only at Step 3. Business-TZ detection reads the wrong manifest location.

## Change

- Require settings.yaml for Step 1, but do not require a project manifest there.
- Require both the root projects.yaml manifest and a project references/ folder for Step 3.
- Treat each configured artifact pattern as required (at least one match per pattern).
- Read the business/technical document type from the canonical work-folder projects.yaml.
- Align the step protocol, question pack and user-facing process with the first-live-Unica-call rule: the initial description pack, the ТЗ content questions and DESCRIPTION GATE are asked only after full initial readiness (index confirmation via control search, a full successful `unica.check {}`, a control metadata read) — before that, only necessary operational questions (project root, source locations).
- Split persistent artifacts (settings.yaml; v8project.yaml; .gitignore; .gitattributes; Git repo + necessary Git index state) from live session readiness (MCP connection; RAM index; control-search result, never persisted). Resume order: check_progress.py → Phase A → unica.view {} workspace check → control search; unchanged artifacts means no repeated discovery/config-generation/Git prep.

## Out of scope

No new preflight checks, no Unica implementation changes, no rendering or dependency changes, and no new persistent session state.

- Add a script-owned, versioned fingerprint baseline to successful progress
  records: SHA-256 of persistent setup file bytes and compact Git-state digests.
  No contents or credentials are stored. Legacy records without fingerprints
  trigger revalidation rather than an assumption of unchanged state.

The Git worktree fingerprint MUST hash the raw tracked diff against HEAD
(`git diff --raw -z --no-abbrev HEAD`), not only status letters. This detects
content changes to already-modified tracked files while omitting untracked
exports.
