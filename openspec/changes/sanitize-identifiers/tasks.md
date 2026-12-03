# Tasks

## 1. Gate first (TEST FIRST)

- [ ] 1.1 `tests/test_no_pii.py`: scan `git ls-files` text files for the
  forbidden identifiers and check `dc:creator`/`cp:lastModifiedBy` of
  every tracked DOCX; PASS/FAIL verdict, non-zero exit on failure.
- [ ] 1.2 Register it in `tests/run_all.py`; confirm it is RED on the
  current tree (customer name present).

## 2. Sanitize the product

- [ ] 2.1 `.zcode/skills/tz-rezultat-hz/SKILL.md`: customer-specific
  example → generic wording.
- [ ] 2.2 `bundle/tz-1c-style/SKILL.md`, `style-card.md`: customer name
  → «Ромашка»; drop the list of real sample file names; codes →
  generic.
- [ ] 2.3 `scripts/README.md`: example file names → generic codes.
- [ ] 2.4 `scripts/extract_spec.py`: comment referencing the customer's
  samples → generic.
- [ ] 2.5 `scripts/preflight.py`: drop the local dev-folder name from a
  comment.

## 3. Sanitize the tests

- [ ] 3.1 `test_samples_layout.py`, `test_find_samples_type.py`,
  `test_init_project_layout.py`, `test_check_projects.py`,
  `test_keep_code_token.py`, `test_title_code_token.py`,
  `test_build_keep_bold.py`, `test_check_progress.py`,
  `run_stage2_tests.py`: customer name → «Ромашка», customer codes →
  generic (distinct where needed).

## 4. Mirrors, verify, commit

- [ ] 4.1 Mirror every skill-file change to `конвейер/` and
  `~/.agents/skills/tz-rezultat-hz/`; `sync_check.py` → «чисто».
- [ ] 4.2 `tests/test_no_pii.py` → PASS; `git grep` for the tokens →
  empty; full suite at baseline.
- [ ] 4.3 `openspec validate sanitize-identifiers --strict`; commit per
  `commit-rules.md`.
