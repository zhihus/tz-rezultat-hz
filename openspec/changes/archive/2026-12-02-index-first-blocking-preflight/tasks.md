# Tasks

## 1. preflight.py (TEST FIRST)

- [x] 1.1 Red test `tests/test_preflight_unica_index.py`:
  - fake process with no answer → `[FAIL]`, timeout 2 s;
  - progress line printed ≥1 time during the wait;
  - `_unica_index_verdict`: ok result → OK; RPC error / invalid_state → FAIL.
- [x] 1.2 `_unica_index_verdict()` — verdict OK/FAIL only (no WARN).
- [x] 1.3 `_check_unica_index(...)` — timeout 900 default; 30 s chunks with
  progress prints; FAIL on timeout / RPC error / invalid_state.
- [x] 1.4 `main()` — move `check_unica()` right after find_config, before
  the rest; keep exit-42 semantics.

## 2. SKILL.md + unica-setup.ru.md

- [x] 2.1 Announcement sentence in Step 1 (before any check).
- [x] 2.2 Blocking-flow text + explicit no-fallback; remove the old
  120 s/export-fallback wording.

## 3. Sync + live run

- [x] 3.1 sync_check.py → «чисто»; copy to ~/.agents/skills/tz-rezultat-hz.
- [x] 3.2 `py -3 tests/run_all.py` — no regressions.
- [x] 3.3 Live preflight in the test workspace — [OK] index, all other checks OK.
