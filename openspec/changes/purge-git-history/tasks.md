# Tasks

## 1. Back up and prepare

- [x] 1.1 `git clone --mirror . temp/pre-purge-backup.git` (outside the
  published tree) so the rewrite is reversible.
- [x] 1.2 Inventory the history: identities
  (`git log --all --format='%an <%ae>'`), forbidden paths
  (`git rev-list --all --objects`), client tokens per blob.

## 2. Rewrite

- [x] 2.1 `--index-filter` (script kept outside the repository) removes
  non-export trees from every commit in the curated export repository only.
- [x] 2.2 `--tree-filter` scrub script replaces client/author
  identifiers in every text file of every commit and removes the
  remaining stray paths (`примеры-тз/`, `шаблон_ТЗ_1С.docx`,
  `ЗАВИСИМОСТИ.md`, compressed duplicates, `конвейер/отчёт_проверки.md`,
  non-product `docs/*`).
- [x] 2.3 `--env-filter` sets the neutral author/committer identity.
- [x] 2.4 `--prune-empty`; delete `refs/original`; `git reflog expire
  --expire=now --all`; `git gc --prune=now`.
- [x] 2.5 Restore the product paths removed by mistake
  (`portable/README.md`, `portable/setup_portable.*`,
  `references/README.md`, `references/business/.gitkeep`,
  `references/tech-tz/.gitkeep`) and commit them with the neutral
  identity (`git config --local user.name/user.email`, amend).

## 3. Verify

- [x] 3.1 `git log --all --format='%an <%ae>' | sort -u` → a single
  neutral identity.
- [x] 3.2 Blob scan of the whole history for the deny tokens (customer
  name, contractor domain, phone, working folder, local dev paths,
  customer document codes) → zero hits.
- [x] 3.3 In the curated export repository, `git rev-list --all --objects`
  contains no path outside the approved export allowlist (including no
  `openspec/` history); this task does not rewrite or untrack `openspec/` in
  the development source repository.
- [x] 3.4 No object larger than 50 MB; pack < 1 MB.
- [x] 3.5 Working tree matches the pre-rewrite tree (156 tracked files);
  `tests/test_no_pii.py` PASS; `tests/run_all.py` PASS (71/71);
  `sync_check.py` prints «чисто» (the installed mirror is also scrubbed).
- [x] 3.6 `openspec validate purge-git-history --strict` passes.

## Note

The installed skill mirror (`~/.agents/skills/tz-rezultat-hz`) had been
sanitized only where it is inside the repository; `references/oneshots-tech.ru.md`
kept the client tokens and was re-synced from the canon as part of 3.5.
