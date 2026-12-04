# Tasks

- [x] Add regression coverage for new projects without a manifest at Step 1.
- [x] Add coverage that Step 3 requires both the manifest and references directory.
- [x] Add coverage for the canonical root manifest and business-TZ Step 6 skip.
- [x] Update check_progress.py and the flat конвейер/ mirror.
- [x] Align SKILL.md, step-protocol.ru.md, question-packs.ru.md, process.md and docs/process-ru.md with first-live-call order.
- [ ] Run focused tests and full regression suite in the local project runtime.
- [ ] Run openspec validate progress-check-project-lifecycle --strict and scripts/sync_check.py after syncing the local installed skill.
- [ ] Archive the OpenSpec change after local validation.
- [ ] Align readiness/resume with the persistent-vs-live split: persistent artifacts (settings.yaml; v8project.yaml; .gitignore; .gitattributes; Git repo + index state) checked at resume; live session readiness (MCP connection; RAM index; control-search result) never persisted; resume order check_progress -> Phase A -> unica.view -> control search; unchanged artifacts = no repeated discovery/config-generation/Git prep; description pack + content questions + DESCRIPTION GATE only after full readiness (index confirmation + unica.check green + control metadata read).

- [ ] Add versioned file/Git fingerprints to successful progress records;
  implement legacy-unverified handling and advance baselines only after a
  successful owning gate.
- [ ] Add regression tests for hash drift, absent optional v8project.local.yaml,
  Git HEAD/index/tracked-status changes, unmerged index and privacy (no raw
  configuration contents or credentials).
- [ ] Verify dependency mapping so only owning/dependent setup stages rerun.

- [ ] Ensure the Git worktree digest hashes tracked blob changes from
  `git diff --raw -z --no-abbrev HEAD`, not only porcelain status codes; verify
  that untracked export files are not enumerated.
