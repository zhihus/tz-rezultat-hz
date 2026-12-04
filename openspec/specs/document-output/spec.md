# document-output Specification

## Purpose
Define the output discipline for generated documents: proofing/editing language follows the language selected in ТЗ metadata (`spec.meta.language`) for every produced artifact (presentation, DOCX, PDF, spreadsheet), and every edit produces a new version file rather than changing the current one in place.

## Requirements

### Requirement: Proofing language follows the ТЗ language

Every generated document — presentation, DOCX, PDF or spreadsheet — MUST use
the proofing/editing language selected by `spec.meta.language`: `ru` maps to
`ru-RU`, `en` maps to `en-US`. If the field is absent, the default is
`ru-RU`. Unsupported language values MUST fail validation before rendering;
the pipeline MUST NOT silently force Russian or guess a language.

For formats that store proofing-language properties, every text-property
element and inherited default MUST carry the selected tag (including runs,
paragraph/style defaults and master/default text styles). PDF and other formats
without equivalent per-run properties MUST carry the corresponding document
language metadata where supported. The same language selection applies across
all output formats; this requirement does not override the versioned-file
rule below.

#### Scenario: Russian document

- **WHEN** `spec.meta.language` is `ru` or is absent
- **THEN** all supported proofing-language properties and document metadata use
  `ru-RU`

#### Scenario: English document

- **WHEN** `spec.meta.language` is `en`
- **THEN** all supported proofing-language properties and document metadata use
  `en-US`

#### Scenario: unsupported language

- **WHEN** `spec.meta.language` contains an unsupported value
- **THEN** validation fails before rendering and no language is guessed

### Requirement: A new version file for every edit

A presentation or a document MUST NOT be edited in place. Every change
MUST produce the next version file (`final13.pptx` from `final12.pptx`),
with the previous version left untouched — even for a small edit. The new
version MUST be derived from the current file, never rebuilt from an
earlier source, so the edits already made by the analyst survive.

#### Scenario: a small edit to the current version
- **WHEN** one element of the current presentation version has to be
  changed
- **THEN** the result is written as the next version file, and the
  current version stays as it was

#### Scenario: analyst edits present in the current version
- **WHEN** the analyst has edited the current version and the next version
  is built
- **THEN** the new file is produced from the analyst's file, and the diff
  against it contains only the agreed changes
