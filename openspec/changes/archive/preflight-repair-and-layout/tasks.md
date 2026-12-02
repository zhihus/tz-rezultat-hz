# Tasks

## 1. preflight.py — gen_py cache auto-repair (TEST FIRST)

- [ ] 1.1 Red test `tests/test_preflight_gen_py.py`:
  - corrupt folder (only `.pyc`) → moved to backup, probe reruns;
  - healthy folder → probe untouched;
  - absent cache → probe runs directly.
- [ ] 1.2 `_gen_py_corrupt_dirs()` in `preflight.py` — scan
  `%TEMP%\gen_py\*\<guid>` folders; return corrupt dirs (contain `.pyc`
  and no `.py`).
- [ ] 1.3 `check_word_com()` — repair corrupt dirs (move to
  `Temp/gen_py_backup/<guid>`) before probing; rerun probe on repair.

## 2. preflight.py — machine-independent soffice finder (TEST FIRST)

- [ ] 2.1 Red test `tests/test_preflight_soffice.py`:
  - scoop path existing → selected;
  - Program Files path existing → selected;
  - nonexistent candidate → skipped;
  - `TZ_SOFFICE` env → always first;
  - no candidates → WARN path unchanged.
- [ ] 2.2 Rewrite `_soffice_candidates()` (env → PATH → Program Files →
  Program Files (x86) → scoop → LocalAppData → portable).

## 3. check_layout.py — accept T3 helper files

- [ ] 3.1 Red test `tests/test_check_layout.py` addition (or helper
  inside an existing test): kitchen with `spec_synonyms.json` → no
  WARN; kitchen with `описание_доработки_67.md` → no WARN.
- [ ] 3.2 `KITCHEN` + `check_version_dir` — add exact
  `spec_synonyms.json` and regex `^описание_доработки.*\.md$`.

## 4. Sync + verification

- [ ] 4.1 Copy changed files to the installed skill
  (`~/.agents/skills/tz-rezultat-hz/scripts/`) and to the dev mirror
  (`конвейер/`).
- [ ] 4.2 Run `tests/` (all green).
- [ ] 4.3 Run `sync_check.py` — must print «чисто».
- [ ] 4.4 Re-run `preflight.py` — Word COM [OK], LibreOffice [OK]
  (scoop), no WARN for the two kitchen files.
- [ ] 4.5 Archive the OpenSpec change.
