# Mapping — Phase A/B registry vs Preflight checks (W01 correction)

Purpose: each dependency the spec (`specs/preflight-integration/spec.md`) lists
for Phase A / Phase B is accounted for exactly once. The registry
(`references/deps.template.ru.yaml` → generated `deps.yaml`) is the source of
truth for dispatch-able rows; everything else is a shared guard, a
preparation action, or a separate check owned by a later wave.

Rules:
- A manifest entry is added ONLY if the check is dispatch-able through
  `deps.yaml` today (its dispatch handler exists in `preflight.py`).
  Otherwise it is normatively marked and NOT presented as a registry row.
- `v8project.yaml` is a Phase B registry row only because it is already a
  dispatch-able row (`_check_unica_v8project_row`); the Git-policy and
  repository-readiness checks are NOT registry rows (see Phase B table).
- No check is invented; no existing check is removed or weakened.
- Phase A checks do not deploy project-local bundle files or relocate user cache entries.
- Final Phase B and compatibility `--phase all` use read-only project/sample/layout checks.

## Phase A — host-level (before any workspace-level `unica.view {}`)

| # | Spec item | Disposition | Owner / wave | Dispatch? |
|---|---|---|---|---|
| A1 | Harness applicability | Separate check (`check_harness` in preflight.py) | W02/W06 | No |
| A2 | Writable work-folder guard | Shared guard (`check_write`) — precedes expensive/external checks | W02 | No |
| A3 | Python/bootstrap runtime | Manifest row `runtime.bootstrap` (name: «tz-rezultat-hz bootstrap (python runtime)») | W01 ✅ | Yes |
| A4 | Pinned package probes | Manifest row `runtime.pinned-packages` (name: «pinned packages: python-docx, PyYAML, PyMuPDF, lxml, pywin32») | W01 ✅ | Yes |
| A5 | Settings | Separate check (`check_settings`) — not a dependency probe | W02 | No |
| A6 | format-agent runtime-source integrity | Separate check (`check_format_agent`) — Phase A verifies runtime source only; no work-folder copy | W04/W08 corrective | No |
| A7 | grilling | Manifest row `skill.grilling` | W01 ✅ | Yes |
| A8 | tz-1c-style + other installed-skill integrity | Manifest rows `skill.tz-1c-style`, `skill.tz-rezultat-hz` (self-skill); `_skill_check` is read-only in Phase A/all: bundle-only skill is FAIL/action, no copy into work folder | W01/W08 corrective | Yes (2 rows) |
| A9 | Word COM / LibreOffice renderer | Manifest rows `rendering.word-com` (required=false, win-x64), `rendering.libreoffice` (required=false); corrupt gen_py is WARN/action and is not moved by Phase A | W01/W08 corrective | Yes |
| A10 | PowerShell | Manifest row `tools.powershell` (required=false, win-x64) | W01 ✅ | Yes |
| A11 | WScript | Manifest row `tools.wscript` (required=false, win-x64) | W01 ✅ | Yes |
| A12 | Unica plugin/runtime/transport slice | Manifest rows `unica.plugin`, `unica.runtime` (required=true, win-x64+linux-x64+darwin-arm64); transport handshake remains inside `check_deps` dispatch, not a separate row | W01 ✅ | Yes |

## Phase B — project/workspace preparation and scoped checks

| # | Spec item | Disposition | Owner / wave | Dispatch? |
|---|---|---|---|---|
| B1 | Project association | Separate Phase B preparation action after the first live `unica.view {}`: `find_config.py` records only the config↔project link in projects.yaml; exits 0/1/2/3/4; exit 3 → script WARN + `config_association_required` user message + pause later preparation; rerun the script after explicit selection using `--path` and/or `--name`; no v8project.yaml creation/modification, no Git preparation, no restart, no exit 42. Preflight Phase A and final Phase B do not invoke find_config; final B verifies association read-only. | W07 (association-only contract and exit handling) / W08 (read-only verification) | No |
| B2 | Canonical project manifest | Separate check (`check_projects`) — not a registry row | W02/W03 | No |
| B3 | Workspace/project layout | Separate check (`check_layout`) — not a registry row; final B/all call `check_project(..., read_only=True)`; no create/move | W03/W08 | No |
| B4 | Sample layout | Separate check (`check_samples_layout`) — not a registry row; final B/all call `read_only=True` | W03/W08 | No |
| B5 | v8project / source sets | Manifest row `unica.v8project` (name: «v8project.yaml (work folder)», required=true, Phase B); dispatched only as its own Phase B row, never inside Phase A plugin/runtime helper | W01/W08 corrective | Yes |
| B6 | Git root and policy | Separate Phase B guard (cf/cfe path guard — runs after workspace/project context, before final read-only B) | W02 (orchestration) / W18 | No |
| B7 | Repository readiness | Later Unica gate (search/control verification) — not a Preflight manifest entry | W13/W16 | No |
| B8 | format-agent work-folder copy | Explicit Phase B preparation action `preflight.py --prepare-format-agent`; copies only a verified runtime source, refuses to overwrite an existing corrupt destination; final B/all validate read-only | W08 corrective | No |

## What is deliberately NOT a registry entry

- W00/W19 orchestration-only items (validation baseline, regression suite) —
  not checks; live outside the registry.
- Preflight steps that need no dispatch-able `deps.yaml` row: shared guards
  (check_write), preparation actions (find_config), project/sample/layout
  checks (check_projects, check_samples_layout, check_layout) and the Git
  policy guard — each is owned by the wave that implements it. Adding fake
  rows would fail dispatch or duplicate an existing handler.

## Counts

- Phase A registry rows: 11 (A3, A4, A7, A8×2, A9×2, A10, A11, A12×2).
- Phase B registry rows: 1 (B5).
- Shared guards: 1 (A2). Preparation actions: 2 (B1, B8). Separate checks: A1, A5,
  A6, A8-tail, B2, B3, B4, B6, B7 — one owner and wave each, not listed as
  registry rows.
