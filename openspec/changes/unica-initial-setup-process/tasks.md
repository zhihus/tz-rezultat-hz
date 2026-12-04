# Tasks

## 0. Mandatory impact-matrix closure

- [x] 0.1 Maintain impact-matrix.md as the per-file inventory. Every UPDATE/ADD
  row states target behavior and concrete verification; every VERIFY/RETAIN
  row states why no normative change is required.
- [x] 0.2 Cross-check every row against the 11-stage algorithm, Phase A/B,
  session/resume, description/research/questions and Step 3 samples pack.
- [x] 0.3 Perform a second full-tree sweep: remaining OpenSpec changes/specs,
  scripts/importers/callers, references/docs, tests/runners, mirrors, CI
  and release tooling. Search semantic dependencies, not only keywords.
- [x] 0.4 Add every newly discovered dependent file with target behavior and
  verification, then repeat the consistency review of the ENTIRE matrix.
  Repeat until a full pass produces no new rows.
- [x] 0.5 Verify exact paths against branch tree. Historical and retained
  files require an explicit reason; a filename match is not enough.

**Scope:** one end-to-end OpenSpec change. The normative process, runtime
implementation, regression tests, agent instructions, user/maintainer
documentation, generated dependency files and deployment mirror MUST be
completed together. No separate implementation change may defer these items.
Do not edit non-OpenSpec files until the implementation tasks below are
actually executed; this task list only defines their required future changes.

## 1. Normative process and cross-change consistency

- [ ] 1.1 Align the 11-stage initial-setup flow and normal-run flow, including
  entry conditions, ordered transitions, stop conditions and blocking gates.
- [ ] 1.2 Align Phase A/Phase B ownership, same-run handoff, deferred checks,
  session-bound validation and final read-only Phase B dispatch.
- [ ] 1.3 Specify `find_config.py` as project-association only; preserve its
  documented exit contract (0/1/2/3/4), including exit 3 = WARN plus explicit
  project selection and pause before project-scoped mutations.
- [ ] 1.4 Align `v8project.yaml`, Git preparation, index warm-up,
  known-symbol control search, complete `unica.check` pagination and
  control-metadata readiness gates.
- [ ] 1.5 Align resume fingerprints, source inventory coverage, current index
  freshness and the distinction between persistent setup state and live
  session readiness.
- [ ] 1.6 Place the one mandatory samples-pack consolidation at the end of
  Step 3, after sample confirmation and before Step 4 extraction. Reuse all
  known answers; Step 5 MUST NOT repeat the pack or ask an answered question.
- [ ] 1.7 Preserve the no-code-from-sample-name rule. A new ТЗ code comes only
  from the user or project manifest; ask it once at its owning question gate.
- [ ] 1.8 Reconcile every affected active change in its own
  `openspec/changes/<change>/` directory, including:
  `unica-first-call-order`, `unica-live-session-warmup`,
  `preflight-restart-check`, `fix-pipeline-live-run-defects`,
  `preflight-algorithm-fixes`, `deps-template`, `deps-walk`,
  `process-flow`, `progress-check-project-lifecycle`,
  `synthetic-samples`, `answer-consistency-check`, `question-packs-batching`,
  `description-gate-script`, `integrate-analyst-methodology`,
  `question-necessity-gate`, `self-grill-immediate-question`,
  `fix-publication-defects`, `run-59-fixes` and `fix-run-59-defects`,
  including its `skill-process` spec. Review proposal/design/tasks listed in
  impact-matrix.md section 3.1 and preserve checked historical task entries.
  Follow impact-matrix.md; do not update
  unrelated proposals/designs/tasks merely because they are adjacent.

- [ ] 1.9 Resolve Step 2/Step 3 question ownership: move BOTH PII mode and
  unresolved target-code questions from Step 2 §2 into the Step 3 samples pack.
  Business-ТЗ asks sanitize/keep; technical-ТЗ persists `sanitize` without a
  question. Reuse manifest/user code; sample filename codes identify reference
  samples only; Step 3a classifies the explicit target code; Step 5 never repeats.
- [ ] 1.12 Extend `init_project.py` with an explicit target-code/PII/scope
  handoff (for example `--doc-code`, `--pii-mode`, `--template-scope`) so the
  Step3 samples-pack answers are persisted with project initialization. The
  script may use sample filename codes only to locate existing reference TZs;
  it MUST NOT derive the target code or emit «НОВОЕ ТЗ» from such a filename.
- [ ] 1.10 Change the source question pack only at these two prompt locations;
  preserve all other verbatim questions/options. Update question-packs,
  integrate-analyst-methodology and fix-run-59-defects contracts/tests.
- [ ] 1.11 Make прогресс.json artifact refs workspace-relative, not absolute.
  Resolve through --work; reject absolute paths, `..`, symlink escapes and
  references outside the work root; legacy absolute-path records are unverified.

## 2. Runtime implementation — canonical source

Canonical source: `.zcode/skills/tz-rezultat-hz/`.

- [ ] 2.1 Implement the full Phase A/Phase B Preflight orchestration in
  `scripts/preflight.py`: explicit phase entry points, existing check mapping,
  requiredness/platform semantics, DEFERRED results, same-run Phase A handoff,
  exit codes 0/1/2 and final-report/message compatibility. Do not retain the
  old exit-42 restart path.
- [ ] 2.2 Implement active-session evidence handling. ZCode session/workspace
  metadata and non-ZCode active-tool-pool evidence must have explicit,
  testable inputs. A standalone Preflight MUST NOT infer that tools are
  present from a missing session ID or make a workspace call before Phase A.
  Missing required evidence is INCOMPLETE.
- [ ] 2.3 Refactor `scripts/find_config.py`: project association and
  `projects.yaml` only; remove its `v8project.yaml` generation and exit-42
  restart behavior. Preserve and test exit codes 0/1/2/3/4.
- [ ] 2.4 Implement the separate post-`unica.view {}` preparation action for
  creating/updating `v8project.yaml` from actual workspace/source-set evidence.
  It MUST NOT infer roots/formats from local filename scanning. Verify the
  file with a second live view before final Phase B dispatch.
- [ ] 2.5 Update `scripts/gen_deps.py` and
  `references/deps.template.ru.yaml` so every dependency is assigned to the
  correct phase. Phase A MUST NOT require project artifacts; Phase B MUST
  validate them. Regenerate `references/deps.yaml`; do not hand-edit it.
- [ ] 2.6 Implement index-readiness sequencing after final Phase B: preserve
  taskId, follow the current tool/task schema for polling, use bounded
  `dependencyPending`/`indexing` handling, and require the full readiness
  tail before DESCRIPTION GATE or analysis.
- [ ] 2.7 Implement durable resume state in `scripts/check_progress.py` and
  shared helpers in `scripts/tz_common.py`: versioned fingerprints for setup
  artifacts/Git state and the required source-inventory freshness contract.
  Do not persist source contents, raw paths, credentials or full file lists.
- [ ] 2.8 Verify the actual Unica API/tool schema for source-inventory and
  indexed-snapshot evidence. Implement only a verifiable supported contract:
  current source inventory and the index snapshot's source identity must be
  comparable. If Unica exposes insufficient evidence, keep freshness
  INCOMPLETE and record the external dependency; do not fabricate a digest or
  claim that an old index is current.
- [ ] 2.9 Implement the Step 3 samples-pack handoff across
  `scripts/find_samples.py`, `scripts/init_project.py`,
  `scripts/tz_tool.py` and `scripts/extract_spec.py` as required:
  persist confirmed samples, document code, PII mode and template scope;
  ensure PII mode is established before extraction; never derive a new code
  from sample names; never repeat known answers at Step 5.
- [ ] 2.10 Update `scripts/user_messages.py` and the Bootstrap entry points
  (`bootstrap.py`, `bootstrap.ps1`, `bootstrap.sh`) only where the final
  invocation, phase handoff, exit-code or blocker-message contract requires it.
  Their unchanged behavior must also be verified.
- [ ] 2.11 Review all touched runtime/configuration files for stale comments,
  docstrings, CLI help, exit-code descriptions and embedded user-facing text;
  implementation is incomplete while any of them describe the former flow.

## 3. Agent instructions and related documentation

Update these files in the same change after the runtime contract is fixed.
They must describe the actual implemented behavior, not a proposed future
behavior.

- [ ] 3.1 Update `.zcode/skills/tz-rezultat-hz/SKILL.md`: Step 1 Phase A/first
  view/Phase B sequence, permitted questions, readiness gates, stop/restart
  rules, Step 3 samples-pack consolidation, PII-before-extraction and Step 5
  reuse of saved values.
- [ ] 3.2 Update canonical references:
  `references/process.md`,
  `references/step-protocol.ru.md`,
  `references/unica-setup.ru.md`,
  `references/question-packs.ru.md`,
  `references/zcode-harness.ru.md`.
  Remove all obsolete first-search, internal-`find_config`, automatic
  `v8project`, unconditional restart, fixed polling-time and Step 5 pack
  instructions.
- [ ] 3.3 Update `scripts/README.md` and user/maintainer descriptions in
  `docs/process-ru.md`, `docs/code-review/preflight-fix-spec.md`,
  `README.md`, `README.ru.md` and `llms.txt` where they describe the
  affected setup, dependency, resume or sample-question process.
- [ ] 3.4 Update the in-scope text/config files in the canonical skill tree,
  including generated dependency documentation. Every changed user-facing
  message and CLI help text must match the same exit/status semantics.
- [ ] 3.5 Reconcile references in related active OpenSpec change files so their
  proposals, designs, tasks and specs do not preserve obsolete behavior.
- [ ] 3.6 Review the complete repository text-file inventory against impact-matrix.md for references to
  the old sequence and record an explicit disposition for every hit:
  update if operational/current; retain only if it is clearly historical and
  non-normative. Keep the dated
  `docs/code-review/preflight-review-2026-12-02.md` and archived OpenSpec
  changes as immutable historical evidence; do not rewrite them.
- [ ] 3.7 Ensure no instruction tells the agent to continue with export fallback
  during initial discovery, initial indexing or initial readiness checks.

## 4. Generated deployment mirror

- [ ] 4.1 Regenerate the corresponding `конвейер/` mirror files from the
  canonical `.zcode/skills/tz-rezultat-hz/` source after implementation and
  documentation updates. This includes each changed script, `SKILL.md`,
  `README.md` and `unica-setup.ru.md`.
- [ ] 4.2 Regenerate the mirror through the repository's established sync
  workflow; do not hand-edit the mirror independently.
- [ ] 4.3 Run `sync_check.py` and require zero missing, extra or differing
  mirrored files. Review any intentionally excluded file explicitly.

## 5. Regression tests and validation

- [ ] 5.1 Update Preflight tests:
  `test_preflight_main.py`, `test_preflight_order.py`,
  `test_preflight_deps.py`, `test_preflight_unica.py`,
  `test_preflight_restart.py`, `test_preflight_unica_index.py`,
  `test_preflight_unica_mcp.py`, `test_preflight_unica_pf12.py`,
  `test_preflight_proc_cleanup.py`, `test_preflight_harness.py`,
  `test_preflight_skills.py`, `test_preflight_extras.py`,
  `test_preflight_gen_py.py`, `test_preflight_format_agent.py`,
  `test_preflight_grilling.py`, `test_preflight_libreoffice.py`,
  `test_preflight_soffice.py`, `test_check_write.py`, `test_check_projects.py`,
  `test_proxy_host_port.py`, `test_proxy_scheme.py`.
- [ ] 5.2 Update Unica tests:
  `test_unica_first_call_order.py`, `test_unica_session_check.py`,
  `test_unica_no_false_ready.py`, `test_unica_probe_verdict.py`,
  `test_unica_warmup_verdict.py`, `test_unica_mcp_config.py`.
- [ ] 5.3 Update configuration, progress, sample and dialog tests:
  `test_find_config_exitcodes.py`, `test_find_config_restart.py`,
  `test_check_progress.py`, `test_process_contract.py`,
  `test_question_packs_contract.py`, `test_init_project_new_tz.py`,
  `test_init_project_layout.py`, `test_find_samples_type.py`,
  `test_samples_layout.py`, `test_progress_hooks.py`.
- [ ] 5.4 Update dependency/runtime and mirror tests where affected:
  `test_runtime_dependencies.py`, `test_sync_check.py`,
  `test_sync_single_install.py`, `test_user_message_protocol.py`,
  `test_no_pii.py`, `test_bootstrap.py`, `test_bootstrap_ps1.py`,
  `test_run_all_verdict.py`, `test_build_release.py`.
- [ ] 5.5 Review all tests importing or exercising changed runtime functions;
  update them in the same change even when they are not listed in 5.1–5.4.
- [ ] 5.6 Add regression coverage for Phase A/Phase B handoff, non-ZCode
  active-tool-pool evidence, taskId-preserving wait behavior, source/index
  freshness (including missing/mismatched inventory evidence), pre-extraction
  PII mode, no duplicate samples/code questions, documentation parity and
  mirror drift.
- [ ] 5.7 Update `test_process_contract.py` and
  `test_question_packs_contract.py` so they reject obsolete phrases and
  enforce the implemented sequence in the canonical instructions.
- [ ] 5.8 Run the focused test groups, then the repository test runner
  (`tests/run_all.py` and applicable stage-specific runner). Record exact
  commands and results; do not report unrun tests as passed.

## 6. Final consistency gate

- [ ] 6.1 Run `openspec validate --strict` for this change and every affected
  active change; record the exact command and result.
- [ ] 6.2 Search all current, non-archived project text files for obsolete
  contracts (first `unica.search`, `find_config` inside Preflight,
  `find_config` generating `v8project.yaml`, exit 42 restart, fixed 7s/900s
  waits, Step 5 samples pack, sample-derived new ТЗ code, old export fallback).
  Every hit must be updated or explicitly classified as historical.
- [ ] 6.3 Review one complete diff containing the OpenSpec, runtime, tests,
  canonical instructions, user docs and mirror. No related change may be
  delivered in a separate follow-up.
- [ ] 6.4 Confirm there is no canonical/mirror drift, no stale CLI/help/comment
  text, and no test or document that still encodes the previous process.
- [ ] 6.5 Repeat the full-tree search after checking the matrix against its
  own contents. Add every additional hit and repeat the complete matrix review.
- [ ] 6.6 Verify matrix closure: no missing paths, no target without a test or
  explicit acceptance criterion, no generated mirror without parity check,
  and no active requirement preserves obsolete ordering.
- [ ] 6.7 Commit the complete, validated change on
  `spec/unica-initial-setup-process`. Do not modify `develop` or rewrite
  public history.

## Explicit exclusions

- Do not modify archived OpenSpec changes or the dated
  `docs/code-review/preflight-review-2026-12-02.md`; these are historical
  records, not current behavior instructions.
- Do not modify unrelated publication policy, release procedures or
  `AGENTS.md` unless the implementation review discovers a direct dependency
  on the changed setup contract.
- Do not change the external Unica plugin/runtime source in this repository.

## 7. Impact matrix authority

- [ ] 7.1 Update impact-matrix.md in the same commit whenever a normative
  correction changes a file's target behavior.
- [ ] 7.2 Review every UPDATE/ADD row as a chain: requirement → implementation
  target → caller/instruction → regression test → mirror/package where applicable.
- [ ] 7.3 Do not close the matrix when only initially known files are listed.
  Closure requires the second-pass sweep and a repeat pass with no new files.
## 8. Second-pass traceability additions

- [ ] 8.1 Verify all active OpenSpec design files listed in impact-matrix.md
  section 3.2, including assumptions about Step 1/Step 2, fixed wait budgets,
  pack placement and final Phase B dispatch.
- [ ] 8.2 Relocate PII and code prompts in question-packs.ru.md and update
  SKILL.md, process.md, question-pack contracts and tests; Step 2 megapack
  no longer owns either value.
- [ ] 8.3 Use workspace-relative progress artifact refs only; check_progress
  resolves them against --work and rejects absolute/traversal/symlink escape;
  update final_gate and progress-hook tests.
- [ ] 8.4 Verify check_layout/final_gate/lint_draft/build_from_spec callers,
  their tracked mirrors and the installed ~/.agents skill copy.
- [ ] 8.5 Repeat full matrix validation after additions; new dependencies
  must be added and the entire matrix rechecked.