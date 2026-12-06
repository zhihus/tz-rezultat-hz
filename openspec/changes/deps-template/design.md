# Design

## Decisions

1. **One declaration schema.** Both template and generated shipped file use
   stable unique `id`, display `name`, `phase: A|B`, boolean `required`,
   optional `platforms` and boolean `enabled` (default true).

2. **No observed result fields in the manifest.** `status`, `severity` and
   observed `path` are not declaration fields. A dispatched check returns a
   structured result containing status, reason, remediation and any observed
   path. Requiredness determines whether an unsuccessful result blocks.

3. **Single source chain.** The template is the sole authoring source;
   `scripts/gen_deps.py` deterministically generates the committed
   `references/deps.yaml`; Preflight consumes only that shipped file. The
   per-workdir deps.yaml model is retired.

4. **Integrity before phase dispatch.** Before Phase A, Preflight validates
   the template and shipped file. If the generated file is missing, it may
   generate it atomically from a valid template and validate the result.
   If an existing file drifts, it MUST NOT silently overwrite it; report FAIL.

5. **Explicit phase invocation.** Preflight invokes
   `check_deps(phase="A")` before `unica.view {}`, then
   `check_deps(phase="B")` after `unica.view {}`, v8project creation and
   Git preparation. B rows in Phase A are `[DEFERRED]`; deferred never means
   passed, skipped or completed.

6. **Enablement semantics.** Required + disabled is [FAIL]. Optional + disabled
   is [SKIP]. Enabled rows dispatch their existing full-depth check.

## Risks

- Template/generated drift is rejected before dispatch.
- A missing shipped file can be reconstructed from the trusted template;
  an existing mismatched file is not overwritten automatically.
## Platform and phase evaluation (normative)

For every row, validate its schema first. Then reject required=true with
enabled=false as a configuration FAIL; report optional enabled=false as SKIP.
For enabled rows, evaluate platform applicability before dispatch. If the
current platform is outside the declared platforms, report NOT_APPLICABLE
without dispatch and without blocking, even when required=true. Requiredness
means mandatory on applicable platforms; it does not make a platform-specific
dependency mandatory on other platforms. On an applicable platform, required
FAIL/INCOMPLETE blocks; optional FAIL/INCOMPLETE is WARN.

The complete runtime status set is PASS, WARN, FAIL, SKIP, NOT_APPLICABLE,
INCOMPLETE and DEFERRED. DEFERRED is used only for records belonging to a
later phase. It is neither PASS nor SKIP and never counts as completed.
