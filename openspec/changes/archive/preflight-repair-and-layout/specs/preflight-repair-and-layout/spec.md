# Spec Delta

## ADDED Requirements

### Requirement: Stale gen_py cache auto-repair

`preflight.py` MUST, before probing Word COM, detect pywin32
`gen_py` typelib folders that contain `.pyc` files but no `.py`
(corrupt stub cache), move them into a backup folder under the OS temp
directory (`gen_py_backup/<guid>`), and rerun the Word COM probe. A
probe failure for a reason other than the corrupt cache MUST NOT be
re-attempted with a repair — only the corrupt-cache case is auto-
repaired.

#### Scenario: corrupt stub cache is present

- **WHEN** `check_word_com()` runs and `gen_py/<ver>/<guid>` contains
  only `.pyc` (no `.py`) files
- **THEN** the folder is moved to `<temp>/gen_py_backup/<guid>` and the
  probe runs again

#### Scenario: cache is absent or healthy

- **WHEN** no corrupt `gen_py` folder exists
- **THEN** the probe runs directly, unchanged

### Requirement: Machine-independent LibreOffice finder

`_soffice_candidates()` MUST resolve LibreOffice without any hardcoded
machine-specific path: `TZ_SOFFICE` env → bare `soffice` (PATH lookup) →
`%ProgramFiles%\LibreOffice\program\soffice.exe` →
`%ProgramFiles(x86)%\LibreOffice\program\soffice.exe` → scoop
(`~/scoop/apps/libreoffice/*/LibreOffice/program/soffice.exe`) →
`%LocalAppData%\Programs\LibreOffice\program\soffice.exe` →
`portable/libreoffice/{program/soffice.exe,soffice}`. Folders/paths
that do not exist MUST be skipped; the first existing candidate is
used. The agent MUST NOT need to set `TZ_SOFFICE` or any environment
variable to find a standard LibreOffice install.

#### Scenario: LibreOffice installed via scoop

- **WHEN** `~/scoop/apps/libreoffice/<version>/LibreOffice/program/soffice.exe`
  exists and no other candidate matches
- **THEN** the finder selects it

#### Scenario: LibreOffice in Program Files

- **WHEN** `%ProgramFiles%\LibreOffice\program\soffice.exe` exists
- **THEN** the finder selects it

### Requirement: Kitchen set accepts T3 helper files

`check_layout.py` MUST treat `spec_synonyms.json` and `описание_доработки*.md`
as legitimate kitchen files and MUST NOT emit a WARN for them at the
`версии/<КОД>/версия-N/` level.

#### Scenario: kitchen folder contains spec_synonyms.json

- **WHEN** `check_version_dir` sees `spec_synonyms.json`
- **THEN** it is skipped silently

#### Scenario: kitchen folder contains описание_доработки_67.md

- **WHEN** `check_version_dir` sees `описание_доработки_<id>.md`
- **THEN** it is skipped silently
