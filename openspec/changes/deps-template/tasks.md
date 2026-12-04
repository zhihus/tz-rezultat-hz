# Tasks

- [x] 1.1 Add the dependency template.
- [x] 1.2 Add check_deps and generated-file validation.
- [x] 1.3 Document dependency checks.
- [x] 1.4 Add initial check_deps tests.
- [x] 1.5 Sync mirrors and commit the initial implementation.
- [ ] 1.6 Define stable id/name/phase/required/platforms/enabled fields in the
  template and generated file; remove static status/severity/observed path.
- [ ] 1.7 Add schema/type/order/drift tests and verify runtime CheckResult
  supplies status/reason/remediation/observed path.
- [ ] 1.8 Add missing-shipped-file atomic generation before Phase A; existing
  drift MUST fail without overwriting.
- [ ] 1.9 Add explicit Phase A and Phase B invocation tests; deferred B rows
  never count as PASS or complete.
- [ ] 1.10 Test required-disabled as FAIL and optional-disabled as SKIP.
