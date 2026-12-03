# document-output Specification

## Purpose
Define the output discipline for generated documents: Russian is the
proofing/editing language of every produced artifact (presentation, DOCX,
PDF, spreadsheet), and every edit produces a new version file rather than
changing the current one in place.

## Requirements

### Requirement: Russian proofing language in generated documents

Every generated document — a presentation, a DOCX, a PDF, a spreadsheet —
MUST carry Russian as its proofing/editing language: `lang="ru-RU"` on
every text-property element (text runs, end-of-paragraph properties,
paragraph and style defaults, including `p:defaultTextStyle` of a
presentation and the text styles of its master). Russian text tagged with
another language is a defect: an editor flags it as misspelled and the
analyst cannot tell real typos from false positives.

#### Scenario: language census of a generated presentation
- **WHEN** the language attributes of a generated `.pptx` are counted
- **THEN** there are no `en-US` (or other non-Russian) language tags left,
  and every text property carries `ru-RU`

#### Scenario: editing a generated document
- **WHEN** the analyst starts typing Russian into a text box of the
  generated document
- **THEN** the new text inherits `ru-RU` and is not underlined as
  misspelled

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
