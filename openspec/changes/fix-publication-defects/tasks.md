# Tasks

## 1. Proxy unavailability is a warning

- [x] 1.1 TEST FIRST: `tests/test_preflight_order.py::test_v3_network_warn_not_fail`
  fails while `preflight.py` prints `[FAIL]` for an unreachable proxy.
- [x] 1.2 `preflight.py`: in `_check_unica_network`, the
  TCP-unreachable branch emits `[WARN] Unica network` with the suffix
  «— не блокер для сборки шаблона»; keep the TLS-unverified branch as
  `[WARN]`.
- [x] 1.3 Mirror the edit to `конвейер/preflight.py` and
  `~/.agents/skills/tz-rezultat-hz/scripts/preflight.py`.

## 2. Verify and commit

- [x] 2.1 `portable/python/python.exe tests/test_preflight_order.py`
  exits 0 and prints the two `[WARN] Unica network` lines.
- [x] 2.2 `scripts/sync_check.py` prints «чисто».
- [x] 2.3 `openspec validate fix-publication-defects --strict` passes;
  commit per `commit-rules.md`.
