# Design: golden-slot-references-business

Single source of truth: `tests/run_tests.py::SAMPLES` (imported by
`tests/run_stage2_tests.py` as `RT.SAMPLES`). `tests/test_double_run.py`
resolves its own `SAMPLES` the same way (kept as a constant, not an import,
for the standalone runner). Golden checks remain data-driven: no samples →
SKIP/INCOMPLETE, never PASS.

Tech samples stay in `references/tech/` untouched. Historical OpenSpec
proposals/archives keep their text (they describe what happened at the time).
