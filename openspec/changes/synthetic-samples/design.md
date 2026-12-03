# Design: synthetic-samples

## Context

The element suite extracts a `spec` from the samples and asserts the
built template matches that spec. Only the message wording calls a value
"golden" (`tests/run_tests.py:154` interpolates `spec[...]`); no numeric
expectation is hardcoded. Therefore the suite is reusable for any sample
set, and the correct fix for the publication goal is to make the
*sample presence* optional rather than to fabricate a fixture that mimics
the customer's documents.

## Decisions

### D1. SKIP, not FAIL, when samples are absent

A missing sample set is an environment condition, not a regression.
`run_tests.py` and `test_double_run.py` MUST detect the absence and exit
0 with an explicit SKIP line, so `run_all.py` reports `element: PASS`.
This keeps a fresh clone green without hiding real pipeline failures
(when samples *are* present, failures still fail).

### D2. Demo lives outside the sample slot

`references/business-tz/` is the slot the golden checks read. If the demo
lived there, the checks would run against the demo and would have to pass
— which is the expensive "author full synthetics" option the owner
declined. So the demo lives in `examples/`, and the element tests keep
reading `references/` (empty by default → SKIP).

### D3. Demo must be processable, not golden

The demo only has to be parseable enough for the quick start to produce
a template; it need not satisfy all 17 element checks. This bounds the
authoring effort.

### D4. Clean metadata

Every shipped DOCX is created with `dc:creator` = `tz-rezultat-hz` and no
other author fields, so the demo carries no personal data.
