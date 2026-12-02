# Proposal: preflight-repair-and-layout

## Why

Live preflight of the tz-rezultat-hz skill reveals three known gaps:

- **Word COM.** When the pywin32 `gen_py` stub cache contains a corrupt
  typelib folder (`*.pyc` without the matching `*.py`), `import
  win32com.client` + `DispatchEx("Word.Application")` fails. Preflight
  only reports the failure — it does not repair. The fix is one folder
  move (to a backup dir) plus a retry; after that, Windows regenerates
  the stubs on the next import.
- **LibreOffice.** `_soffice_candidates()` only tries `TZ_SOFFICE` env,
  bare `soffice` on PATH and a `portable/libreoffice/` folder. A
  scoop or Program Files install (the exact setup used on this
  computer) is missed, producing a false "не найден". The finder must
  resolve soffice on any machine without a hardcoded path.
- **Layout.** `check_layout.py` flags two files that are legitimate
  part of the T3/build flow but are not in the kitchen set, so every
  run prints spurious warnings:
  `spec_synonyms.json` (extract T3b) and `описание_доработки_*.md`
  (the description of the change, expected in the version-1 kitchen
  folder per the layout contract).

## What Changes

- **`preflight.py`**:
  - `_gen_py_corrupt_dirs()` — detects `gen_py/<ver>/<guid>/` folders
    that contain `.pyc` files but no `.py`.
  - `check_word_com()` — repairs the corrupt folders (move to
    `Temp/gen_py_backup/<guid>`) before the COM probe, then probes
    once more. The probe stays in the same process; the corrupt
    folder must not import again.
  - `_soffice_candidates()` — machine-independent candidates: env var
    → bare PATH name → `%ProgramFiles%\LibreOffice\program\soffice.exe`
    → `%ProgramFiles(x86)%\LibreOffice\program\soffice.exe` → Program
    Files (x86) → scoop (`~/scoop/apps/libreoffice/*/LibreOffice/
    program/soffice.exe`) → `%LocalAppData%\Programs\LibreOffice/...`
    → `portable/`. Only paths that exist are used.
- **`check_layout.py`** (`check_version_dir`): accept `spec_synonyms.json`
  and `описание_доработки*.md` (regex) in the kitchen; those files are
  expected at version-N level, per the ТЗ layout contract.

## Out of scope

- The generated `.pyc` backup files themselves (kept under Temp; never
  committed).
- Any change to the result DOCX naming or the result layout in `тз/` —
  the layout script's existing fix behavior stays unchanged.
- No change to the overall layout rules (a kitchen folder is still a
  kitchen folder).
