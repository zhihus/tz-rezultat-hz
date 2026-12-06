# Proposal: deps-walk

## Why

Dependency checks need a deterministic dispatcher with a single generated
manifest, explicit phases and no project-specific duplicate declaration file.

## What Changes

- Replace the old workdir instance model with one generated
  `references/deps.yaml`.
- Define records with stable id, name, phase, required, optional platforms and
  enabled fields. Runtime statuses/reasons/paths are check output, not manifest
  fields.
- Dispatch records in file order within explicit Phase A or Phase B calls.
  Phase B rows show [DEFERRED] in Phase A and do not count as complete.
- Required disabled rows fail; optional disabled rows may be skipped.
- Missing generated file is recreated atomically from a validated template
  before Phase A; an existing drifted file fails without silent overwrite.
- Preserve the full depth of the existing per-dependency checks.

## Impact

- deps template/generated file, generator, preflight dispatcher, tests,
  dependency and initial-setup OpenSpec contracts.
