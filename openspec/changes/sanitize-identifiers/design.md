# Design: sanitize-identifiers

## Context

The customer name survived the scope change because it lives in prose
and fixtures, not in the removed sample documents: the skill's SKILL.md
uses it as an example ("for Ромашка the version is «[N ]»"), the
bundled style layer documents the style *of that customer's authors*,
and eleven tests use it as a fixture folder/file name.

## Decisions

### D1. One fictional identity everywhere

Use the constants the pipeline already treats as fictional
(`extract_spec.py`: `_GENERIC_ORGS = ["Ромашка", …]`,
`И.И. Иванов`, `ФР.000.00.00.0-00`, `+7 (999) 123-45-67`,
`info@example.com`). One identity across demo samples, docs and
fixtures means a reader never sees two different "examples" and the
gate has a single allow-list.

### D2. Customer document codes are identifiers too

Codes such as `ФР.000.00.00.0-47` identify the customer's internal
document numbering. They are replaced by `ФР.000.00.00.0-NN`. Where a
test distinguishes files by code, the codes stay distinct.

### D3. Style layer keeps the style, loses the provenance

`bundle/tz-1c-style/` describes *how* the sample authors write. That is
the product; the customer name and the list of real sample file names
are not. The style description stays verbatim, the provenance line
becomes generic.

### D4. The gate scans tracked files, not the working tree

`git ls-files` is the definition of "published". The gate therefore
also covers files added later, and it stays green for ignored local
material (`openspec/`, `temp/`, the runtime).

### D5. The gate also reads DOCX metadata

Text scanning alone would miss `docProps/core.xml`, which is exactly
where the original leak was. The gate opens every tracked DOCX and
checks `dc:creator` / `cp:lastModifiedBy`.

## Verification

- `tests/test_no_pii.py` → PASS (was FAIL before the rewrite).
- `git grep` for the forbidden tokens → empty.
- Full suite unchanged: `standalone: 69/70` (the single failure is the
  pre-existing `test_preflight_order.py`, fixed in change
  `fix-publication-defects`).
- `sync_check.py` → «чисто».
