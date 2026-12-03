# Design: test-runner-verdict-parsing

Single function `verdict(output)` in `tests/run_all.py`. It scans lines
backwards for the last `ИТОГ:` line and extracts uppercase tokens with
`re.findall(r"[A-Z]+")`. Classification:

- `FAIL` token present → FAIL;
- `INCOMPLETE` token, or status token `SKIP` without a `PASS` token → INCOMPLETE;
- `PASS` token → parse `SKIP=(\d+)` (the uppercased line); skip>0 → INCOMPLETE, else PASS;
- otherwise → None (caller falls back to exit code).

The skip counter is parsed from the uppercased line (`SKIP=`) so the check
is case-insensitive with the uppercased output. Rationale: tokens
distinguish the status word from the numeric skip counter that shares the
substring "skip".

Regression test: pure unit test importing `verdict` — no subprocess, no I/O.
