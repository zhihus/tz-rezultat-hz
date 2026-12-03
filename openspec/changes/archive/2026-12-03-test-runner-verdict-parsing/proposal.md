# Proposal: test-runner-verdict-parsing

## Why
`tests/run_all.py::verdict()` parses the `[ИТОГ: ...]` line by substring:
"PASS (4/4, skip=0)" contains the substring "SKIP" (inside "skip=0"), so a
passed suite with zero skipped checks is reported as INCOMPLETE. The true
skip count is invisible to the parser, and a suite that passes the
mandatory checks while skipping some is misclassified the other way.

## What Changes
- `verdict()` parses the status as a token: FAIL wins, INCOMPLETE wins over
  PASS, "SKIP" only counts when it is the status token (not part of
  "skip=N"), and a PASS with skip>0 is reported INCOMPLETE.
- New regression test `tests/test_run_all_verdict.py` covering the
  misclassification cases.

## Capabilities
- `test-runner-verdict` (ADDED): PASS/FAIL/INCOMPLETE classification of the
  `[ИТОГ: ...]` line in `run_all.py`.

## Impact
- Only the status classifier and one new test file; no other behavior.
