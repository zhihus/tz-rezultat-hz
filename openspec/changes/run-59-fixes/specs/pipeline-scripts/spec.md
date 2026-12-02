# Spec Delta

## ADDED Requirements

### Requirement: ПВХ lookup in both export variants

`_config_lookup` (lint_draft.py, used by check_map.py) MUST accept BOTH
ПВХ variants: the single tag ChartOfCharacteristicType AND the wrapper
MetaDataObject → ChartOfCharacteristicTypes (plural) → Properties/Name as
seen in Designer exports.

#### Scenario: ПВХ in the wrapper variant
- **WHEN** the export defines a ПВХ object as MetaDataObject →
  ChartOfCharacteristicTypes → Properties/Name
- **THEN** _config_lookup finds the object (e.g. рткНастройки)

### Requirement: Form paths in backend.target

check_map MUST accept form paths «Обработка.X.Форма.Y» in backend.target
(resolved by the Forms/<Y> catalog inside object X, extension first).

#### Scenario: form path in target
- **WHEN** backend.target = «Обработка.рткОтчёт.Форма.ФормаОтчёта»
- **THEN** the path resolves via Forms/ФормаОтчёта inside
  Обработка.рткОтчёт (extension first) and passes

### Requirement: G7 synonym==name legit when confirmed by the export

G7: a synonym equal to the name MUST be accepted when confirmed by the
export (the synonym in the XML equals the name) — the «человеческий
синоним» requirement MUST NOT apply to such objects.

#### Scenario: synonym equals the name in the export
- **WHEN** the synonym in the XML equals the object name
- **THEN** G7 does not require a «человеческий синоним» — passes

### Requirement: Synonym naming rule (prefix/postfix)

A synonym MUST NOT start with the extension prefix (the prefix is for
names, not synonyms) — G7 MUST fail; a synonym MAY end with a postfix
(e.g. «(РТК)») matching spec.meta.naming.synonym_postfix when derived.
Object names carry the prefix and normally no postfix (the name postfix
is NOT checked).

#### Scenario: synonym with the extension prefix
- **WHEN** a synonym starts with the prefix «ртк»
- **THEN** G7 FAIL — the prefix is for names, not synonyms

#### Scenario: synonym with a postfix
- **WHEN** a synonym ends with «(РТК)» and spec.meta.naming.synonym_postfix
  is set
- **THEN** G7 passes (the postfix is legit)

### Requirement: final_gate --work flag

final_gate.py MUST accept a `--work` flag (like verify_template.py); the
format-agent lookup order MUST be `<work>/format-agent-skill`,
`<work>/.zcode/skills/format-agent-skill`, cwd.

#### Scenario: final_gate with --work
- **WHEN** final_gate is invoked with `--work <folder>`
- **THEN** format-agent is looked up in `<work>/format-agent-skill`,
  `<work>/.zcode/skills/format-agent-skill`, then cwd

### Requirement: tz_tool build --pii flag

The build subcommand of tz_tool.py MUST accept `--pii {sanitize,keep}`
like extract/run and pass it through to build_from_spec.

#### Scenario: build with --pii keep
- **WHEN** tz_tool build is invoked with `--pii keep`
- **THEN** build_from_spec receives `--pii keep`

### Requirement: check_description --text flag

check_description.py MUST accept `--text "<описание>"` (it writes the
description file itself) so that an analyst's «Введу текстом» answer does
not require manual file creation.

#### Scenario: description provided as text
- **WHEN** check_description is invoked with `--text «<описание>»`
- **THEN** the description file is created by the script and checked

### Requirement: check_layout whitelist for versioned artifacts

check_layout.py MUST NOT WARN versioned artifacts (вопросы_ответы_<КОД>.md,
дифф_разделов.md) at the versions/<КОД>/ level.

#### Scenario: versioned artifact at the version level
- **WHEN** versions/<КОД>/ contains вопросы_ответы_<КОД>.md
- **THEN** check_layout does not WARN

### Requirement: G19 tabular section / column check

A new lint_draft rule [G19]: a «табличная часть X» or column name
mentioned in the draft MUST exist in the export (TabularSections/
attributes/columns via _config_lookup), else [G19] MUST fail.

#### Scenario: invented tabular section
- **WHEN** the draft mentions «табличная часть По учёту» but the export
  has no such section
- **THEN** [G19] FAIL — the tabular section does not exist

### Requirement: diff_description script

A new script diff_description.py MUST accept an old and a new description
and print ONLY the changed fragments; it is used after the first
description approval to publish diffs instead of re-pasting the full
document.

#### Scenario: description diff
- **WHEN** diff_description is invoked with an old and a new description
- **THEN** only the changed fragments are printed

### Requirement: Preflight path guard

Preflight MUST resolve the cf/cfe paths to absolute, check their
existence, and print the ready-to-copy lines «--config ext=... --config
main=...»; a missing path MUST produce an explicit FAIL before the gates.

#### Scenario: missing cf path
- **WHEN** the cf path does not exist
- **THEN** preflight prints an explicit FAIL before the gates

#### Scenario: valid paths
- **WHEN** cf/cfe exist
- **THEN** the lines «--config ext=... --config main=...» are printed