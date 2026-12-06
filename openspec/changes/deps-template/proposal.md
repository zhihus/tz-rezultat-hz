# Proposal: deps-template

## Why

Preflight needs one auditable declaration of each dependency, including its
phase, requiredness and platform applicability. The existing manifest blurs
declarations with runtime statuses and observed paths.

## What Changes

- `references/deps.template.ru.yaml` is the sole authoring source.
- `scripts/gen_deps.py` deterministically generates committed
  `references/deps.yaml`; Preflight consumes only this shipped file.
- Each record declares stable `id`, `name`, `phase: A|B`, boolean
  `required`, optional `platforms` and boolean `enabled` (default true).
- Runtime status/reason/remediation/observed path come from the dispatched
  check; manifest fields `status`, `severity` and observed `path` are
  prohibited.
- Phase A executes A records; B records are explicitly `[DEFERRED]`.
  Phase B runs only after `unica.view {}`, v8project preparation and Git.
- Missing generated file is rebuilt atomically from a valid template before
  Phase A. An existing mismatched file is a blocker and is not silently
  overwritten.
- Required records cannot be disabled. Optional disabled records may be
  skipped. The per-project `<workdir>/deps.yaml` model is retired.

## Impact

- Dependency template/generated file, generator and Preflight dispatcher;
- tests for schema, generation, dispatch and Phase A/B;
- adjacent dependency and initial-setup OpenSpec changes.
Platform semantics are explicit: required dependencies are mandatory only on
applicable platforms. An enabled required dependency for another platform is
NOT_APPLICABLE and non-blocking; required+disabled is FAIL; optional+disabled
is SKIP. Runtime results include DEFERRED for later-phase checks; DEFERRED is
never PASS or completion.
