# Purge the git history

## Why

The curated export repository is being published, and its **history** is
published with it. The history contained customer sample documents (real ТЗ DOCX),
client identifiers (customer name, document codes, phone, e-mail,
contractor domain) inside earlier revisions of product files, the
author's real name and e-mail in all 360 commits, and the 250 MB
portable runtime. All of this MUST be removed before publication. The
owner explicitly authorised rewriting the history (this lifts the
`commit-rules.md` §3.1 prohibition); there are no remotes, so no other
clone is invalidated.

## What Changes

- History rewritten with `git filter-branch`:
  1. `--index-filter` removes non-product trees from every commit in the
     export repository (`archive/`, `dev-runs/`, `openspec/`, `references/` old client
     samples, `portable/python/`, `temp/`, `презентации/`, `промпты/`,
     `итерации/`, `tests/results/`, `примеры-тз/`, sibling skills,
     `.zcode/plans`, `.zcode/commands`, non-free bundles);
  2. `--tree-filter` scrubs client/author identifiers from the content
     of every text file in every commit and drops the remaining stray
     paths;
  3. `--env-filter` replaces author and committer identity with the
     neutral `tz-rezultat-hz <info@example.com>`
     in every commit;
  4. `--prune-empty`, then `refs/original` deletion, reflog expiry and
     `git gc --prune=now`.
- The product paths that the index pass removed by mistake
  (`portable/README.md`, `portable/setup_portable.*`,
  `references/README.md`, `references/*/.gitkeep`) are restored.
- The local repo identity is set to the neutral identity so later
  commits stay clean.

## Capabilities

- `public-distribution` (MODIFIED): no commit, tree, or blob in the
  published history may contain customer data, personal data, or
  non-product paths; every commit MUST carry the neutral identity.

## Impact

- All commit SHAs change; history shrinks from 360 to 189 commits
  (commits that only touched removed paths were pruned) and the pack
  from ~90 MB to <1 MB.
- A pre-rewrite mirror backup is kept outside the publication tree
  (`temp/pre-purge-backup.git`).
- OpenSpec artifacts are retained in the development source repository and
  are not copied into the curated export tree. The history rewrite applies
  only to the export repository; it MUST NOT delete or untrack `openspec/` in
  the development source repository.
