# Design

## Decisions

1. **One generated dispatch file.** `references/deps.template.ru.yaml` is
   the sole authoring source; `scripts/gen_deps.py` creates committed
   `references/deps.yaml`; the per-workdir deps.yaml model is retired.

2. **One declaration schema.** Stable unique `id`, display `name`,
   `phase: A|B`, boolean `required`, optional `platforms` and boolean
   `enabled`. Runtime status/reason/remediation/observed path are returned
   by the check function, not stored in the manifest.

3. **Explicit two-phase dispatch.** Phase A evaluates A records and reports B
   records as `[DEFERRED]`; Phase B is invoked only after `unica.view {}`,
   v8project creation/validation and Git preparation. Deferred is not done.

4. **Per-row dispatch.** Each stable id maps to an existing, full-depth check
   slice. File order determines dispatch order within each phase.

5. **Enablement.** Required + disabled is [FAIL]. Optional + disabled is
   [SKIP]. Enabled rows execute their own check and return a structured status.

6. **Artifact integrity before checks.** Missing shipped deps.yaml is
   atomically regenerated from the valid template before Phase A; drift in an
   existing generated file is [FAIL] and is not silently overwritten.

## Risks

- A new record id must be wired to a concrete check; unknown/unmapped ids fail
  closed rather than being treated as successful.
- Platform-inapplicable records are NOT_APPLICABLE, not PASS.
## Platform applicability and deferred results

Validate each row, then apply enablement, then platform applicability, then
dispatch. required=true with enabled=false is a configuration FAIL;
optional enabled=false is SKIP. An enabled row not applicable to the current
platform is NOT_APPLICABLE and non-blocking even if required=true: required
means mandatory only where the dependency applies. Applicable required
FAIL/INCOMPLETE blocks; optional FAIL/INCOMPLETE is WARN.

The report status DEFERRED is reserved for a check assigned to a later phase.
It is not PASS, SKIP or completion. A deferred required Phase B row does not
block Phase A's transition, but prevents overall readiness until Phase B
executes and passes.
