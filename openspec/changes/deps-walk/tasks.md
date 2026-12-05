# Tasks

- [x] 1.1 OpenSpec deps-walk baseline.
- [x] 1.2 Initial template rewrite and generator design.
- [x] 1.3 Initial generator and dispatcher test-first work.
- [x] 1.4 Initial per-row check dispatch.
- [x] 1.5 Initial SKILL and mirror alignment.
- [x] 1.6 Define the single declaration schema: id/name/phase/required/
  platforms/enabled; remove static status/severity/observed path fields.
- [ ] 1.7 Implement explicit check_deps(phase="A") and check_deps(phase="B");
  deferred B rows never count as PASS or completed.
- [ ] 1.8 Rebuild missing shipped deps.yaml before Phase A; mismatch fails
  without silently overwriting existing generated data.
- [ ] 1.9 Add tests for schema drift, duplicate/unmapped ids, required-disabled,
  optional-disabled, missing artifact recovery and Phase A/B ordering.
