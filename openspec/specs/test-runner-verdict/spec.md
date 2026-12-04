# test-runner-verdict Specification

## Purpose
Define how the aggregate test runner interprets suite verdicts, including FAIL precedence, treatment of skipped or incomplete suites, and conditions under which PASS is valid.

## Requirements

### Requirement: run_all verdict parsing
The `run_all.py` verdict parser SHALL classify the last `[ИТОГ: ...]` line
by token, not substring: a FAIL token wins; an INCOMPLETE token or a status
token "SKIP" marks INCOMPLETE; a PASS token marks PASS only when the parsed
skip counter is absent or zero, otherwise INCOMPLETE.

#### Scenario: PASS with skip=0
- **WHEN** the harness prints `ИТОГ: PASS (4/4, skip=0)`
- **THEN** the suite is reported PASS

#### Scenario: PASS with skip>0
- **WHEN** the harness prints `ИТОГ: PASS (3/4, skip=1)`
- **THEN** the suite is reported INCOMPLETE

#### Scenario: SKIP status
- **WHEN** the harness prints `ИТОГ: SKIP (0/0)`
- **THEN** the suite is reported INCOMPLETE

#### Scenario: FAIL token
- **WHEN** the harness prints `ИТОГ: FAIL (2/3)`
- **THEN** the suite is reported FAIL
