# Proposal: synthetic-samples

## Why

Removing the real customer samples (change `public-repo-scope`) exposed a
hard coupling: the element test suite builds its golden template from
`references/business-tz` (`tests/run_tests.py:10`,
`tests/test_double_run.py:29`). With the folder gone the suite reports
`standalone: 65/70, element: FAIL` instead of the baseline `69/70,
element: PASS`.

The element checks are almost entirely derived from the samples
(`spec` is extracted from them, then the built template is compared to
that spec) — only the message text mentions a "golden" value. So the
suite is a *data-driven* tool: it validates the pipeline against whatever
samples are supplied. It should not hard-require a specific sample set.

Decision (owner, 2026-11-24): make the suite resilient — SKIP (exit 0)
when no samples are present — and ship a small **synthetic** demo sample
set for the README quick start. A user who drops their own samples into `references/business/` gets the full golden checks. The old `references/business-tz/` path is retired as the user-sample slot.

## What Changes

- **Element tests become sample-optional**: `tests/run_tests.py` and
  `tests/test_double_run.py` MUST print a SKIP verdict and exit 0 when
  the samples folder contains no DOCX, instead of failing.
- **Sample slot**: the element tests read a user-provided folder,
  default `references/business/` (kept as a documented slot; empty by
  default). This keeps the golden checks available to anyone who has
  samples, without committing anyone's data.
- **Synthetic demo set**: a small, client-free demo under `examples/`
  (`examples/business-tz/`, `examples/tech-tz/`) with fictional content
  («Ромашка», «И.И. Иванов», `ФР.000.00.00.0-00`, `+7 (999) 123-45-67`,
  `info@example.pro`) and clean document metadata (`dc:creator` =
  `tz-rezultat-hz`). It is what the README quick start points at.
- **README / llms.txt** updated to the `examples/` quick-start path.

## Capabilities

### New: sample-handling

How the repository handles document samples: element tests are
data-driven and degrade to SKIP when no samples are supplied; the
repository ships only synthetic, client-free demo samples; the folder
the golden checks read is a user-provided slot.

## Impact

- `tests/run_tests.py`, `tests/test_double_run.py` (SKIP behaviour).
- `examples/` (new demo set), `references/` (slot with `.gitkeep`).
- `README.md`, `llms.txt` (quick-start path).
