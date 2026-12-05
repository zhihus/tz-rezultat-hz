# Tasks

- [x] 1.1 Add the dependency template.
- [x] 1.2 Add check_deps and generated-file validation.
- [x] 1.3 Document dependency checks.
- [x] 1.4 Add initial check_deps tests.
- [x] 1.5 Sync mirrors and commit the initial implementation.
- [x] 1.6 Define stable id/name/phase/required/platforms/enabled fields in the
  template and generated file; remove static status/severity/observed path.
- [x] 1.7a [W01] Add schema/type/order/drift tests: missing required rejected,
  id/name must be strings, phase must be exactly A|B (no lowercase
  normalization), required+disabled rejected, unknown keys, duplicate ids,
  empty sections, order preservation, determinism, template/generated drift
  and parity. (done in test_gen_deps.py; 29/29)
- [ ] 1.7b [W02] Verify runtime CheckResult supplies status/reason/
  remediation/observed path (orchestration contract, not schema).
- [ ] 1.8 Add missing-shipped-file atomic generation before Phase A; existing
  drift MUST fail without overwriting.
- [ ] 1.9 Add explicit Phase A and Phase B invocation tests; deferred B rows
  never count as PASS or complete.
- [ ] 1.10 Test required-disabled as FAIL and optional-disabled as SKIP.
