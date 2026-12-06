# Unica (1С MCP plugin) — work-folder setup process

Lesson 2026-11-20 (sess_54d8495b / sess_eee3356c: without Unica a run stalled for hours). Preflight checks cache/config/network (check_unica); THIS file is the process: what the model does, when, and why.

## Launch chain (5 links; any broken → no `unica.*` tools in the session). Preflight now PROVES the live session: `[OK] Unica link` (config.json → `mcp.servers.unica`, command file, version) + `[OK] Unica session` (log event `mcp.server.connected` for the active session + work folder). A handshake OK proves only the cache binary, NOT the session or the index — the index is warmed by the first live call (Call discipline §1).

1. `~/.zcode/cli/config.json` → `plugins.enabledPlugins."unica@unica": true`.
   WORKING METHOD (2026-11-21, plan B): the ZCode plugin resolver ignores MCP even inline — register the server DIRECTLY in `~/.zcode/cli/config.json` → mcp.servers.unica: command = the DIRECT unica.exe from runtimes (no sh/bootstrap — the bootstrap layer needs HOME/USERPROFILE which are missing in ZCode's stripped spawn env → «Connection closed»), env: WITHOUT UNICA_HOST_CONTEXT_REQUIRED (with it Unica expects host context Codex-style → «host did not supply workspace context»; without it it takes the workspace from cwd — ZCode spawns with the project workingDirectory; proven 2026-11-21: unica.check → «workspace is ready»), UNICA_PROVIDER_STATE_DIR=<data>/unica/provider-state, UNICA_RUNTIME_CACHE_DIR=<data>/runtimes. The path is pinned to version 0.13.0: after a plugin update, replace the version in the path (find unica.exe in runtimes/unica). Config backup — config.json.bak-unica.
2. `~/.zcode/cli/plugins/cache/unica/unica/<version>/.zcode-plugin/plugin.json` → key `mcpServers` — WHAT to run. IMPORTANT (defect 2026-11-20): ZCode supports only the INLINE mcpServers object; a file reference (`"mcpServers": "./.mcp.json"`, as in Unica's original) is silently ignored — the server is not registered and absent from logs. Fixed: inline with absolute paths (the author's stock launch — git alias + launch.sh — replaced by a direct launch.sh call via the absolute sh.exe of Git for Windows). Original backup — `plugin.json.bak`; a plugin update resets it → repeat.
3. `<plugin>/bootstrap/launch.sh` — picks the binary by OS/arch → `bootstrap/bin/win-x64/unica-bootstrap.exe run --plugin-root …`
4. `unica-bootstrap.exe` checks the pinned runtime and starts `unica.exe` — the stdio MCP server. Runtime cache: `~/.zcode/cli/plugins/data/unica@unica/runtimes/` (`unica/…`, `bsl-analyzer/…`, `v8-runner/…`).
5. Work folder: `unica.exe` reads `v8project.yaml` in the workspace ROOT (source paths — cf/cfe INSIDE the workspace only) — the link to a specific configuration. MCP isolation: workspace.

Is MCP alive? (not the same as preflight): log `~/.zcode/cli/log/zcode-YYYY-MM-DD.jsonl` → events `mcp.server.connected`/`mcp.server.failed` (`mcpServerName`), or a manual probe: initialize request over stdio in launch.sh → serverInfo.unica reply (2026-11-20: HANDSHAKE OK, v0.13.0).

## Operating conditions (all four mandatory)

1. **1С configuration INSIDE the work folder.** `v8project.yaml` outside does not work by design: `source-set[].path` must lie inside the workspace (no `..`, no absolute/symlinked paths outward — errors `invalid_source_root` / `source_set.path_unsafe`). Config outside the project → copy it into the work folder (e.g. `1c-shared/cf`, `1c-shared/cfe`).
2. **`v8project.yaml` in the work-folder root**, with relative source paths. It is created/updated during Phase B preparation from the actual `unica.view {}` result; local `find_config.py` discovery does NOT create it or infer Unica source sets. The model must use the live view as the source of truth.
3. **Plugin enabled**: `~/.zcode/cli/config.json` → `plugins.enabledPlugins` → `"unica@unica": true` (explicit entry wins).
4. **A NEW ZCode session** in that folder is required only when Unica plugin/MCP registration changes. Project-association ambiguity is separate: `find_config.py` itself reports WARN + the existing user message and returns exit 3. Pause later Phase B preparation and resolve the stated cause: correct the config path, choose a unique project, create/init a missing project or correct duplicate manifest entries. Rerun `find_config.py` with `--path` and/or `--name` where applicable; continue only on exit 0. Exit 3 MUST NOT trigger an MCP restart.

## Runtime dependency closure (W06R, mandatory)

Preflight checks the **whole** runtime closure, not only `unica`:

- The only source of runtime content is the **selected plugin root** `runtime-manifest.json` — its `pluginVersion` is the plugin version, each `artifacts.<name>.version` is the component version, and the expected path of every file is `<effective runtime root>/<artifact>/<version>--<asset sha256>/<target>/<files[].path>`. Nothing is hardcoded (the runtime content is not remembered anywhere else).
- The effective runtime root is read from `mcp.servers.unica.env.UNICA_RUNTIME_CACHE_DIR` (same source as MCP launch); `preflight`, bootstrap and MCP use one agreed root. A MCP command that lies outside it is reported as a warning.
- **Every** artifact with a target-entry for the actual host platform is checked: every declared `files[].path` must exist with the exact manifest `sha256`. A stale directory (wrong version, missing/wrong sha, `.ready.json` without the binary) does **not** satisfy the requirement — it is a blocker, not a pass.
- If anything is missing/corrupt → one `bootstrap prefetch` call for the selected plugin root; exit code 0 does **not** prove the install: after prefetch the manifest is re-read and the **whole** applicable set is re-verified — a stale/corrupt pre-existing file fails again. No partial PASS.
- Plugin root selection is by the version **declared** in `config.json` (`enabledPlugins["unica@unica"]` or the version in the MCP `command`), never by the maximum directory/version name.
- Before a full PASS, **no workspace operations**: Phase A handoff is emitted only on a fully clean result (no blocking FAIL/INCOMPLETE/SKIP); otherwise it is absent and Phase B stays blocked.
- One prefetch call only; no manual downloads, no `pip install`, no sha/version bypass, no deletion of old cache dirs.

## Model actions (by step)

1. Start with Bootstrap and `preflight.py --phase A`; this verifies the format-agent runtime source but does not copy it into the work folder. Continue only on a clean Phase A result and capture its handoff run_id.
2. After the first live `unica.view {}`, run `find_config.py` separately with `--path <selected-config-root> --work <workdir>` and optional `--name <project-name>`. Exit 3 pauses preparation: pass its existing user message and resolve the cause from the diagnostic (correct the path, create/initialize a missing project, choose a unique project or correct duplicate records). Rerun find_config with `--path` and/or `--name` where applicable (not Preflight). After exit 0, prepare `v8project.yaml` from the actual view, prepare Git/policy files, repeat `unica.view {}`, run `preflight.py --work <workdir> --prepare-format-agent`, then run final read-only `preflight.py --phase B --run-id <same-Phase-A-run_id>`.
3. User asks «проверь Юник» mid-session: dig to the CAUSE, not the symptom — plugin in cache (`~/.zcode/cli/plugins/cache/unica`)? runtime in `data/unica@unica/runtimes` (`bin/win-x64/unica.exe`)? `v8project.yaml` in the root? paths INSIDE the workspace? process/handshake? An «unavailable» report without a cause is an error (E-56 style).
4. Network: direct HTTPS may be blocked (VPN/proxy, e.g. Clash `127.0.0.1:7897`). Preflight finds the proxy (env + Windows registry) and downloads the runtime through it ITSELF (`[ИСПРАВЛЕНО]`). Manual path — set `HTTPS_PROXY`/`HTTP_PROXY` before bootstrap.
5. Restart the ZCode session only when plugin/MCP registration changes require a new session. Creating/updating `v8project.yaml` is workspace preparation: verify it with the post-preparation live `unica.view {}` before final read-only Phase B. An unresolved exit 3 from find_config pauses the process; it is not a restart condition.

## Health check

- `unica.check` → `workspace is ready`, `sourceSelectionError: None`.
- `unica.view` on the config root → a task starts (`taskId`).
- Non-blocking warning `git.repository_absent` — does not affect reads (fixed by `git init` in the work-folder root, optional).

## Call discipline (2026-12-03, unica-live-session-warmup)

1. FIRST unica call — after a GREEN preflight (`[OK] Unica link` + `[OK] Unica session`). Warm-up is NOT a script: preflight does NOT warm the index and does NOT claim its readiness — the index is built in the RAM of the LIVE session process by the first live call `unica.search` (the agent). If the `unica.*` tools are absent from the session pool → STOP with a message to restart the session; launching the binary instead of a live MCP call is FORBIDDEN. The first live call precedes `check_description.py` (DESCRIPTION GATE), questions to the user, domain analysis, and sample search — those run only after the index is confirmed warm (Step 1 item 6).
2. TOOL SCHEMA — BEFORE the call. Parameter limits come from the deferred tool's schema (defect 2026-11-22: waitMs 8000 with a max of 7000 — my call error, not the plugin's).
3. ASYNC is NORMAL, not a failure. `unica_docs`/`unica_search` may go «working» (the index is built in the RAM of the live session, NOT on disk). Readiness verdict — ONLY a valid result: not `working`, no error/isError, no `invalid_state`, not empty. `working` (taskId) → poll `unica_task_result` every 7 s.
4. WARM-UP BUDGET — 900 s from the FIRST call (single rule; the «900 s vs 2×7 s» contradiction is resolved: 900 s is the warm-up budget of the first call; 2×7 s is the poll limit of REPEATED calls when the index is already warm). Timeout → STOP: report the cause, do NOT continue the work; the non-blocking fallback (see below) is FORBIDDEN for warm-up — it applies ONLY to repeated calls.
5. «deadline expired during invocation submit» = daemon busy/fresh — retry after a minute, not immediately.
6. An expired async task expires by TTL (1 h) on its own; nothing to «clean» — indexes are not stored on disk (provider-state ~84 KB, task bookkeeping).

## Non-blocking fallback (ONLY for repeated calls with a warm index)

- Applies ONLY to repeated calls when the index is already warm (already confirmed in the session): on async «working» past the poll limit (2 × 7 s) — do NOT block the work: continue the scan by export (cf/cfe), return to Unica later.
- The FIRST call (warm-up) has NO export fallback: timeout 900 s → STOP (Call discipline §4).
- A Unica task lives 1 h: after other work, return via `unica_task_result` (tool schema — BEFORE the call); if the task finished — use its result, the export scan counts as DRAFT (mark it in исследование.md).
- `unica.view` over metadata collections works synchronously and reliably — prefer it over global searches on the first scan.
