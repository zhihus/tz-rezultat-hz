# Proposal: golden-slot-references-business

## Why
The golden element-check suite (`tests/run_tests.py`, `tests/run_stage2_tests.py`,
`tests/test_double_run.py`) reads business samples from `references/business-tz/`
(a slot introduced for the synthetic-samples change, 2026-11-24). The canonical
samples layout everywhere else in the product (`preflight.check_samples_layout`,
`find_samples.py`, SKILL.md п.119, `tests/test_samples_layout.py`) is
`references/business/` (business ТЗ) + `references/tech/` (technical ТЗ). A user
who drops samples where the product expects them finds the golden checks silently
skipping. This is a real sync failure.

## What Changes
- The golden checks read `references/business/` (business samples only); the
  tech slot `references/tech/` stays out of the golden suite.
- All current references to `references/business-tz/` in tests, docs and tool
  docstring are updated (`tests/run_tests.py`, `tests/test_double_run.py`,
  `tests/run_stage2_tests.py` via import, `llms.txt`, `tz_tool.py` docstring
  canon + mirror). Historical OpenSpec records are NOT rewritten.
- Regression test asserts the slot path and that no live file references the
  retired slot name.

## Capabilities
- `golden-slot-references-business` (ADDED): where the golden element suite
  reads its sample inputs from.

## Impact
- Test infra + docs only. Tech samples are untouched. Sample files are
  user-provided and never committed.
