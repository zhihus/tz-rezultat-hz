# Design

Keep the existing eight-step progress model and progress-record format.

The artifact table becomes an explicit set of required glob groups: every listed pattern must match at least one path. Step 1 contains only settings.yaml; the project manifest is moved to Step 3 alongside projects/*/references. Business-TZ detection reads the root projects.yaml (with the existing projects/projects.yaml compatibility location).

The §1 description request, the ТЗ content questions and DESCRIPTION GATE are allowed only after full initial readiness (index confirmation via control search, a full successful `unica.check {}` over all pages, and a control metadata read via `unica.view {at}`) — not merely after the first live Unica result. Before that, only necessary operational questions (project root, source locations) are allowed. This removes the old "after first search" rule and the conflict between the prohibition on pre-warm-up questions and the old placement of the description pack.

No session readiness is added to прогресс.json; Unica readiness remains a live-session confirmation by the agent.

**Index readiness and resume.** Two kinds of state stay separate: persistent artifacts (settings.yaml; v8project.yaml; .gitignore; .gitattributes; Git repo + necessary Git index state) are checked at resume and at setup and determine whether the initial setup must be repeated; live session readiness (active MCP connection; RAM index; control-search result) is NEVER written to прогресс.json. Resume order: check_progress.py FIRST → Phase A → workspace verification via unica.view {} (workspaceRoot/source sets vs expected v8project.yaml) → control search; unchanged artifacts means no repeated discovery/config-generation/Git prep; changed artifacts means only the corresponding setup stages repeat. Only then does the agent continue from the reported first unfinished step; never from memory.

## Fingerprint implementation decision

Progress records carry an append-only, versioned fingerprint snapshot written
only by the owning successful script gate. The snapshot hashes exact file bytes
for settings.yaml, projects.yaml, v8project.yaml, v8project.local.yaml,
.gitignore and .gitattributes; records explicit present/absent states; and
captures a digest of canonical Git root identity, HEAD, git write-tree and
tracked-worktree diff. The diff is SHA-256 of
`git diff --raw -z --no-abbrev HEAD`, which captures tracked blob changes and
omits untracked export files. It stores no file contents, credentials or raw local
paths and does not enumerate untracked exports. Missing legacy fingerprints
are unverified. A new baseline replaces the effective baseline only after the
owning stage passes. check_progress maps changed artifacts to their owning
and dependent stages rather than forcing a full setup on every mismatch.
