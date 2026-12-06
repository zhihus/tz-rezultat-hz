# Spec Delta

## ADDED Requirements

### Requirement: Element tests are sample-optional

`tests/run_tests.py` and `tests/test_double_run.py` MUST detect the
absence of DOCX samples and, when none are present, print a SKIP verdict
and exit 0. When samples ARE present, the checks MUST run unchanged and
failures MUST still be reported.

#### Scenario: no samples are present

- **WHEN** the samples folder contains no DOCX
- **THEN** the test prints SKIP and exits 0 (no failure); under the aggregate
  verdict contract, a clean clone with this optional suite skipped is expected
  to produce overall INCOMPLETE rather than PASS or FAIL

#### Scenario: samples are present

- **WHEN** the samples folder contains DOCX
- **THEN** the element checks run and any mismatch is reported as a
  failure

### Requirement: Golden checks read a user-provided sample slot

The element tests MUST read user-provided samples from
`references/business/`, the canonical empty sample slot defined by
`golden-slot-references-business`. The tests MUST NOT read user samples from
`references/business-tz/`, the retired user-sample path. The synthetic demo set under
`examples/business-tz/` is a separate fixture and MUST NOT be treated as the
user-provided golden slot.

#### Scenario: a user supplies samples

- **WHEN** a user places their own DOCX in `references/business/`
- **THEN** the golden element checks run against them

### Requirement: Only synthetic, client-free demo samples are shipped

The repository MUST ship only synthetic demo samples, under `examples/`,
with fictional content and clean document metadata (`dc:creator` =
`tz-rezultat-hz`). It MUST NOT ship any real customer document.

#### Scenario: a real document is added

- **WHEN** a document containing real customer data would be added to
  `examples/`
- **THEN** this is FORBIDDEN — only synthetic, client-free content is
  allowed

### Requirement: The demo set is processable

The synthetic demo set is independent of the user-sample slot and MUST be
processable by the pipeline: `tz_tool.py run --folder examples/business-tz`
MUST produce `spec.json` and a DOCX template.

#### Scenario: running the quick start on the demo

- **WHEN** `tz_tool.py run --folder examples/business-tz` is executed
- **THEN** `spec.json` and a DOCX template are produced
