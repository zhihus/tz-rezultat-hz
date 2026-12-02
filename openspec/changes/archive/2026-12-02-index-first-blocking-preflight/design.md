# Design: index-first-blocking-preflight

## Context

`preflight.py` already spawns a real MCP session to warm the index:
`_unica_index()` (spawns `unica-bootstrap.exe run --plugin-root <root>`
with cwd=work, sends `initialize` then `tools/call unica.search` with a
generic query, waits one line per id). The changes are surgical:

1. `_check_unica_index(plugin_root, target, work, timeout=900)` — default
   timeout 120→900; replace the single `t2.join(timeout)` with a loop
   (30 s chunks, prints `[индекс] формируется… (уже N с)`); initialize
   wait keeps short (60 s); verdict on any failure → [FAIL] not [WARN].
2. `_unica_index_verdict()` — returns ("OK", "") or ("FAIL", why) for
   RPC error / invalid_state. No separate WARN concept.
3. `main()` — move `check_unica()` after find_config, before the
   runtime/word/libreoffice/skills/layout checks. The warm-up inside
   `check_unica` is unchanged in place, so it moves along with it.
4. `SKILL.md` Step 1 and `references/unica-setup.ru.md` — announcement
   line before any check; no handshake-poll loops by the agent.

## Alternatives considered

- UserPromptSubmit hook — REJECTED: the agent-driven flow already
  guarantees ordering without hooks; a hook would be a second, fragile
  mechanism.
- A separate `scripts/unica_index.py` — REJECTED: duplicates the warm-up
  logic; preflight stays one call.
- Keep 120 s and WARN — REJECTED by the requirement: preflight MUST NOT
  pass until the index is ready.

## Risks

- 900 s blocking call makes preflight slow (~15 min on cold folder) —
  by design; the user is told upfront and the progress loop keeps them
  informed.
- MCP server dies mid-wait — covered by the same FAIL path (no answer).
