# Tasks

**Scope:** OpenSpec only. Every task below changes or validates normative
specification files. Runtime scripts, product documentation, mirrors, tests,
test execution and packaging belong to a separate implementation change.

## 1. Normative process

- [ ] 1.1 Align the 11-stage initial-setup flow and normal-run flow, including
  entry conditions, ordered transitions and blocking gates.
- [ ] 1.2 Align Phase A/Phase B ownership, same-run handoff, deferred checks,
  session-bound validation and final Phase B dispatch.
- [ ] 1.3 Specify `find_config.py` as project-association only; preserve the
  documented exit-code contract (0/1/2/3/4), including exit 3 = WARN plus
  explicit user selection and pause before project-scoped mutations.
- [ ] 1.4 Align `v8project.yaml`, Git preparation, index warm-up, control-search,
  complete `unica.check` pagination and metadata-read gates.
- [ ] 1.5 Align resume fingerprints, source inventory coverage and the
  distinction between persistent setup state and current-session index readiness.

## 2. Cross-change specification reconciliation

- [ ] 2.1 Reconcile every affected active change in its own
  `openspec/changes/<change>/` directory; do not duplicate unrelated
  capabilities in this change.
- [ ] 2.2 Preserve existing requiredness, status semantics, remediation and
  output contracts while changing only the contradictory phase/order rules.
- [ ] 2.3 Restrict Unica export fallback to ordinary Deep Research after the
  complete initial setup has been verified; keep initial discovery, warm-up,
  control-search and initial `unica.check` blocking.
- [ ] 2.4 Clarify that sample-dependent suites may emit SKIP on a clean clone
  without user samples and that the aggregate verdict is INCOMPLETE, not FAIL.

## 3. Validation and review

- [ ] 3.1 Run `openspec validate --strict` for the target change and every
  affected active change; record the exact command and result.
- [ ] 3.2 Review the complete OpenSpec diff for internal contradictions,
  conflicting active deltas and accidental changes outside `openspec/**`.
- [ ] 3.3 Confirm the development-source/export-repository identities and
  allowed refs before treating this branch as an authorized development
  destination or publishing any development content.
- [ ] 3.4 Commit only the approved OpenSpec changes. Do not implement code,
  edit product documentation, update mirrors or run product tests in this change.

## Follow-up

After the normative model is approved and the development repository identity
is unambiguous, create a separate implementation change/task for runtime,
documentation, mirror and regression-test work. Do not archive this change
until its specification review and validation requirements are satisfied.
