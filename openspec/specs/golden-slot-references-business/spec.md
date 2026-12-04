# golden-slot-references-business Specification

## Purpose
Define the canonical sample directory used by the golden element-check suite and distinguish that user-provided sample slot from the shipped synthetic demo set.

## Requirements

### Requirement: golden slot = references/business/
The golden element-check suite (`tests/run_tests.py`, `tests/test_double_run.py`,
`tests/run_stage2_tests.py`) SHALL resolve its user-provided business-sample slot to
`references/business/` relative to the repository root. It SHALL NOT use the
retired `references/business-tz/` path. Synthetic demo documents remain separate
under `examples/business-tz/`; they are not the user-provided golden slot.
`references/tech/` is out of scope for this golden suite.

#### Scenario: slot path resolved
- **WHEN** `tests/run_tests.py` is imported
- **THEN** `SAMPLES` equals `<repo>/references/business`

#### Scenario: no live references to retired slot
- **WHEN** live source files (`.py`, `.md`, `.txt` at the repo root, tests,
  skill scripts, `конвейер/`) are scanned
- **THEN** no live file references `references/business-tz/`
