# Tasks

## 1. Publication scope: untrack non-product paths

- [x] 1.1 Move the real sample documents OUT of the repository to an
  external folder (`приватная папка с материалами`),
  because `temp/` is cleared daily and would destroy customer data:
  `references/business-tz/`, `references/tech-tz/`.
- [x] 1.2 Move to `temp/` (do not delete) and untrack:
  `archive/`, `dev-runs/`, tracked `temp/*`, `tests/results/`,
  `презентации/`, `подготовка ко встрече.md`, `конвейer`.
  (`презентации/final9.pptx` was locked by an open PowerPoint and is
  untracked only; the file itself stays outside the commit.)
- [x] 1.3 Untrack the setup-generated runtime:
  `.zcode/skills/tz-rezultat-hz/portable/python/` (`git rm --cached -r`,
  keep on disk).
- [x] 1.4 Untrack non-product skills and commands: `.zcode/skills/`
  siblings (`format-agent-skill`, `docx-template`, `openspec-*`,
  `perfectly-replicate-writing-skills-ru`, top-level `tz-1c-style`),
  `.zcode/commands/opsx/`.
- [x] 1.5 Untrack license-incompatible bundles:
  `.zcode/skills/tz-rezultat-hz/bundle/format-agent-skill` (PolyForm
  Noncommercial) and `bundle/grilling` (third-party). Keep
  `bundle/tz-1c-style`.
- [x] 1.6 Move project-specific studies out of `docs/`
  (`sample-facts.ru.md`, `cross-analysis-of-samples.ru.md`,
  `layout-failure-analysis.ru.md`, `plan-template-tz.ru.md`,
  `план-доработки-v2.md`, `dependencies.ru.md`, `catalog-list.ru.md`);
  keep `docs/process-ru.md`.

## 2. Ignore and attribute rules

- [x] 2.1 `.gitignore`: add `/openspec/`, `/archive/`, `/dev-runs/`,
  `/tests/results/`, `/презентации/`, `~$*`, `*.pptx`. Do NOT ignore
  `references/` (synthetic samples land there in change
  `synthetic-samples`); anchor the patterns to the repo root so the
  skill's own `references/` folder is unaffected.
- [x] 2.2 New `.gitattributes`: `* text=auto`, `*.sh`/`*.py`/`*.bat`
  LF, `*.docx`/`*.pptx` binary.
- [x] 2.3 `sync_check.py`: extend `IGNORE` so the setup-generated
  runtime folder is skipped; mirror the change to `конвейер/` and
  `~/.agents/skills/tz-rezultat-hz/`.

## 3. Identity rename

- [x] 3.1 `AGENTS.md`: rename `dev-репозиторий` → `tz-rezultat-hz`;
  drop `archive/`, `temp/`, `dev-runs/`, `openspec/`, the two-install
  rule, and the customer-specific file-name pattern.
- [x] 3.2 `llms.txt`: same rename; fix the "(fictional data)" claim;
  drop non-published directories.
- [x] 3.3 `README.md`: same rename; update paths; keep quick start
  pointing at the (future) synthetic samples. The concrete
  `examples/business-tz` path is set by change `synthetic-samples`
  (task 4.1), because that folder does not exist yet in this change.

## 4. Verify and commit

- [x] 4.1 `git ls-files` contains no non-product path; `git status`
  clean apart from intended moves.
- [x] 4.2 `sync_check.py` prints «чисто»; full test suite still passes
  (`portable/python/python.exe tests/run_all.py`) — baseline
  `standalone: 69/70`; the single failure is the pre-existing
  environment-caused `test_preflight_order.py` (fixed in change
  `fix-publication-defects`).
- [x] 4.3 `openspec validate public-repo-scope --strict` passes; commit
  per `commit-rules.md`.

## Note

`openspec/` stays tracked in this change and is untracked at the very
end (it is gitignored now, so it never enters a publication commit);
the OpenSpec artifacts for the publication work are therefore
local-only by the owner's scope decision ("product only").
