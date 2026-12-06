# Design: pii-gate-fixture-parity

## Context

`sanitize-identifiers/design.md` D1 already approves two synthetic contact
fixtures. The gate's allow-lists lagged behind that decision. The W05
platform-tools test also returned absolute Windows paths from `shutil.which`
mocks, although only successful executable discovery was under test.

## Decisions

### D1. Reuse exact approved values

Add only `noreply@example.invalid` to `EMAIL_OK` and
`+7 (000) 000-00-00` to `PHONE_OK`. Do not add wildcard/domain/prefix
allowances.

### D2. Preserve detector strictness

Keep `EMAIL_RE`, `PHONE_RE`, `PATH_RE` and the tracked-file scan unchanged.
A self-check in `test_no_pii.py` accepts the exact approved values and proves
that a different valid e-mail and phone are still detected. The negative
contact strings are assembled from fragments so the self-check does not
introduce new literal contact values into the scanned source file.

### D3. Use path-independent executable mocks

Return `powershell.exe` and `wscript.exe` from the platform-tools test mocks.
Assert that each executable name is preserved in checker output.
