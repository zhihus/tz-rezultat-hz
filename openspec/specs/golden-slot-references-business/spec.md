# golden-slot-references-business Specification

## Purpose
TBD - created by archiving change golden-slot-references-business. Update Purpose after archive.

## Requirements

### Requirement: golden slot = references/business/
The golden element-check suite (`tests/run_tests.py`, `tests/test_double_run.py`,
`tests/run_stage2_tests.py`) SHALL resolve its business-sample folder to
`references/business/` relative to the repository root, and SHALL NOT reference
the retired `references/business-tz/` slot. `references/tech/` is out of scope
for the golden suite.

#### Scenario: slot path resolved
- **WHEN** `tests/run_tests.py` is imported
- **THEN** `SAMPLES` equals `<repo>/references/business`

#### Scenario: no live references to retired slot
- **WHEN** live source files (`.py`, `.md`, `.txt` at the repo root, tests,
  skill scripts, `конвейер/`) are scanned
- **THEN** no live file references `references/business-tz/`
