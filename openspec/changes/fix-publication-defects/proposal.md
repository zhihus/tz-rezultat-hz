# Fix publication defects

## Why

The publication-readiness audit found one automated check that fails for
an environment reason rather than a product defect: `preflight.py`
reports an unreachable proxy as `[FAIL]`, so
`tests/test_preflight_order.py::test_v3_network_warn_not_fail` fails in
any environment without the corporate proxy. The template build needs no
network (it parses local samples), so an unreachable proxy is an
environment condition and MUST be a warning. The other audit items
(`openspec validate`, the `конвейер/SKILL.md` divergence) are local
dev-process concerns and are out of publication scope.

## What Changes

- `preflight.py`: an unreachable proxy (`TCP` unreachable) is reported as
  `[WARN]` with the wording «не блокер для сборки шаблона» instead of
  `[FAIL]`; the reachable-but-unverified TLS case stays `[WARN]`.
- Mirrors updated in the same commit: `конвейер/preflight.py`,
  `~/.agents/skills/tz-rezultat-hz/scripts/preflight.py`.

## Capabilities

- `preflight-gate` (MODIFIED): network unavailability of the Unica
  proxy MUST NOT block the template build.

## Impact

- Only the preflight report wording/severity changes; no pipeline
  behaviour change. `tests/test_preflight_order.py` becomes green.
