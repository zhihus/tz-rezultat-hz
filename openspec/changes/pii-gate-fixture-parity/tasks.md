# Tasks

## 1. Gate and fixture alignment

- [x] 1.1 Add only the exact synthetic e-mail and phone values approved by
  `sanitize-identifiers/design.md` to the corresponding allow-lists.
- [x] 1.2 Add gate self-checks for acceptance of approved values and detection
  of other syntactically valid e-mail and phone values.
- [x] 1.3 Replace absolute Windows paths in PowerShell/WScript test mocks with
  executable names and assert those names in checker output.

## 2. Verification

- [x] 2.1 Run `tests/test_no_pii.py` and verify PASS.
- [x] 2.2 Run `tests/test_preflight_platform_tools.py` and verify PASS.
- [x] 2.3 Run the full `tests/run_all.py`; distinguish known baseline failures
  from new failures.
- [x] 2.4 Validate this OpenSpec change with `openspec validate --strict
  pii-gate-fixture-parity`.
