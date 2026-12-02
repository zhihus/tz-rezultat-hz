# Proposal: sanitize-identifiers

## Why

The published tree still carries the customer's real identity: the name
«Ромашка» appears in 19 tracked files (the skill SKILL.md, the
bundled style layer, `scripts/README.md`, an `extract_spec.py` comment,
and 11 test fixtures), together with the customer's document codes
(`ФР.000.00.00.0-47`, `ФР.000.00.00.0-15`, …) and a local dev-folder name
(`demo-workspace`, `демо-рабочий каталог`). None of this may be published:
the customer name is confidential business information and the local
paths leak the author's machine layout.

## What Changes

- Replace the customer name with the pipeline's canonical fictional
  organization «Ромашка» in every published file.
- Replace the customer's document codes with generic
  `ФР.000.00.00.0-NN` codes (kept distinct where a test needs several).
- Drop the list of real sample file names from the bundled style layer;
  keep the style description.
- Neutralize the local dev-folder references in comments.
- Add an automated gate `tests/test_no_pii.py` that fails when any
  tracked file (or any tracked DOCX metadata) contains a forbidden
  identifier — written first, red on the current tree.

## Capabilities

- `anonymization` (new): published content is customer-free, and the
  property is enforced by a test, not by review.

## Impact

- Skill files: `SKILL.md`, `scripts/README.md`, `scripts/extract_spec.py`
  (comment), `bundle/tz-1c-style/{SKILL.md,style-card.md}` — plus the
  `конвейер/` mirror and the installed mirror.
- Tests: `test_samples_layout.py`, `test_find_samples_type.py`,
  `test_init_project_layout.py`, `test_check_projects.py`,
  `test_keep_code_token.py`, `test_title_code_token.py`,
  `test_build_keep_bold.py`, `test_check_progress.py`,
  `run_stage2_tests.py`.
- New: `tests/test_no_pii.py`.
- No behavior change: only literal identifiers in text, comments and
  fixtures.
