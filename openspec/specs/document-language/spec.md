# document-language Specification

## Purpose
Define the pipeline's discipline for the proofing language of a produced
document: every explicit language tag and the inherited default MUST be the
document language, the check always runs in the final gate and cannot be
skipped, and a fix always writes a new file instead of editing in place.

## Requirements

### Requirement: Document proofing language is checked

The pipeline MUST check the proofing language of a produced document, whole
package, not body only: every explicit language tag MUST be the document
language, and the language the editor inherits for newly typed text MUST be
set and equal to it (DOCX — `docDefaults` and `themeFontLang`; PPTX — the
presentation `defaultTextStyle` and the master text styles). A foreign tag
or a missing default is a defect: the editor checks Russian text with a
foreign dictionary and underlines it.

#### Scenario: a DOCX carrying the customer's Word language
- **WHEN** a produced DOCX has `it-IT` in `docDefaults` (inherited from the
  samples) and `en-US` in `themeFontLang`
- **THEN** the check reports FAIL with the offending part and tag

#### Scenario: a presentation without a default language
- **WHEN** a `.pptx` has no language in the presentation/master styles and
  `lang="en-US"` on a run
- **THEN** the check reports FAIL — both the missing default and the tag

#### Scenario: a clean document
- **WHEN** the document language is Russian everywhere
- **THEN** the check reports OK and exits 0

### Requirement: The pipeline sets the document language itself

The template builder and the renderer MUST set the document language right
after saving the document, taken from the ТЗ language
(`spec.meta.language`: ru → `ru-RU`, en → `en-US`). If the field is absent,
the default MUST be `ru-RU`; unsupported values MUST be rejected rather than
silently mapped. This is deterministic and MUST NOT involve the model. The customer's samples carry their own Word language, so a document
built from them is NOT handed over as is.

#### Scenario: template built from a customer sample
- **WHEN** `build_from_spec.py` saves the template
- **THEN** the saved template already carries the ТЗ language in all text
  properties and defaults

#### Scenario: final document produced by the renderer
- **WHEN** `render_md.py` saves the final DOCX
- **THEN** the saved DOCX carries the ТЗ language, and the report line
  names it

### Requirement: The language check always runs in the final gate

The language check MUST run on every final_gate invocation and MUST NOT be
skippable through `--skip` (unlike map, lint and filled blocks). A step 8
result is not closed while the language check is not clean.

#### Scenario: final gate over a document with a foreign language
- **WHEN** final_gate runs over a DOCX whose language is not Russian
- **THEN** the language block FAILs, the summary lists it as a failing
  block, and the exit code is 1

#### Scenario: final gate over a clean document
- **WHEN** final_gate runs over a DOCX with the Russian proofing language
- **THEN** the language block reports OK and does not fail the run

### Requirement: Fixing a document language never edits in place

The language fix MUST write a NEW file (`--fix --out <new file>`); fixing
in place, or with `--out` equal to the source, MUST be refused with a
usage error. A document always keeps its previous version.

#### Scenario: fix without an output path
- **WHEN** the fix is requested without `--out`
- **THEN** the command refuses (exit 2) and prescribes giving a new file

#### Scenario: fix into the source file
- **WHEN** `--out` points at the source document
- **THEN** the command refuses (exit 2) and the source stays untouched

#### Scenario: a fixed copy
- **WHEN** the fix is written to a new file
- **THEN** the new file is clean per the check, and the source document
  still has its original tags
