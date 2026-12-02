# Proposal: index-first-blocking-preflight

## Why

The Unica project index is built lazily — inside the live MCP process, when
the first real `unica.search` call arrives. There is no separate "build
index" command and no on-disk index artifact: the first call in a fresh
folder can take minutes.

Today `preflight.py` warms the index only at the end of the Unica block
(after harness/runtime/Word COM/LibreOffice/skills checks), with a 120 s
deadline, and on failure it prints a [WARN] plus a "scan by export with a
note" fallback. The agent therefore reaches the first real Unica call
unprepared: it either waits silently or bypasses the plugin and walks
files.

Requirement: the index must be built FIRST, before any other check, and
the preflight must NOT pass while the index is missing. The filter must
be deterministic (a script, not the model) so the user sees progress and
does not wait silently.

## What Changes

- `preflight.py`:
  - `_check_unica_index()` — default timeout 120 s → 900 s; progress loop
    that prints `[индекс] формируется… (уже N с)` every 30 s while waiting;
    verdicts on `initialize` / search timeout, RPC error and `invalid_state`
    are [FAIL] (not [WARN]) with a fix path; no "scan by export" fallback.
  - `main()` — reorder: after `find_config.py` (unchanged, exit 42 stops
    everything) the index warm-up runs before all other checks
    (harness/runtime/Word COM/LibreOffice/skills/layout stay, just after).
- `SKILL.md` + `references/unica-setup.ru.md` — the Step 1 announcement
  message and the blocking behaviour: agent waits for the one script call,
  does not poll, does not go on until [OK].
- New test `tests/test_preflight_unica_index.py` — timeout → FAIL (not WARN);
  progress line printed; `_unica_index_verdict` OK/FAIL logic.

## Out of Scope

- No changes to v8project.yaml, find_config, folder layout, client
  config.json; no hooks; no new files outside the skill; no deletions.
