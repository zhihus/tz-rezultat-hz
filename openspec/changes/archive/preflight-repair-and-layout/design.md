# Design: preflight-repair-and-layout

## gen_py auto-repair

`pywin32` caches typelib stubs under
`%TEMP%\gen_py\<python-ver>\<typelib-guid>\`. A corrupt cache holds only
`.pyc` files (e.g. from a stale install), so `import win32com.client`
succeeds with the broken module but `mod.CLSIDToClassMap` is missing →
`AttributeError` in `AddModuleToCache`. Windows/pywin32 regenerates the
stubs on demand if the folder is absent.

Repair strategy:

1. Before probing, scan `gen_py/3.11/<guid>` folders. A folder is
   corrupt if it contains `.pyc` and no `.py`.
2. Move the corrupt folder to `gen_py_backup/<guid>` inside the same
   `gen_py` root's parent temp dir (one move, reversible).
3. Retry the COM probe in the same process. `import win32com.client`
   is idempotent; a previously-imported broken module in `sys.modules`
   is the one risk — preflight's host interpreter imports win32com
   only here, so no earlier broken import exists.
4. If the probe still fails (and no corrupt folder was found), report
   the existing WARN/ДЕЙСТВИЕ — no silent retry.

Only the corrupt-cache case is auto-repaired. Other probe failures
stay visible to the agent.

## soffice finder

Replaced with a `_soffice_candidates()` list that appends only
candidates that exist or are PATH-resolvable; the first existing one wins.
Program Files and scoop paths are built with `os.path.expanduser` and
`%ProgramFiles%` env (with fallbacks). The env var `TZ_SOFFICE` stays as
the first candidate (explicit user override, never machine-specific
by default).

## check_layout KITCHEN

`KITCHEN` gains two entries handling names that vary by id:
- `spec_synonyms.json` — exact name (T3b writes one per version).
- `описание_доработки*.md` — matched by regex
  `^описание_доработки.*\.md$` (one per version-1).

`check_version_dir` accepts exact matches plus the regex; other files
keep the current behavior (WARN).

## No structural change

No new modules, no new files. `temp/` in a version kitchen stays the
scratch space; nothing here moves files.
