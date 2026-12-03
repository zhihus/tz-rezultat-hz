# Spec Delta

## ADDED Requirements

### Requirement: Published files carry no customer identifiers

Every tracked file MUST be free of customer identifiers: the customer
name, the customer's document codes, personal names, phone numbers,
e-mail addresses, and local developer paths. The pipeline's fictional
constants (`«Ромашка»`, `И.И. Иванов`, `ФР.000.00.00.0-00`,
`+7 (999) 123-45-67`, `info@example.com`) MUST be used instead.

#### Scenario: a tracked file names the customer

- **WHEN** a tracked text file contains the customer name, one of the
  customer's document codes, or a local developer path
- **THEN** the anonymization gate fails and the file MUST be rewritten
  with a fictional identifier

#### Scenario: a test needs several document codes

- **WHEN** a fixture needs more than one code
- **THEN** it uses distinct generic codes (`ФР.000.00.00.0-01`,
  `ФР.000.00.00.0-02`, …) so the structural behavior under test is
  preserved

### Requirement: Tracked DOCX metadata is anonymous

Every tracked DOCX MUST have `dc:creator` equal to `tz-rezultat-hz` (or
empty) and MUST NOT carry personal names, e-mail addresses or
organization names in `docProps/core.xml` or `docProps/app.xml`.

#### Scenario: a shipped DOCX has an author

- **WHEN** a tracked DOCX has `dc:creator` or `cp:lastModifiedBy` set
  to anything other than `tz-rezultat-hz`
- **THEN** the anonymization gate fails

### Requirement: The anonymization gate is a test

`tests/test_no_pii.py` MUST scan all tracked files (via `git ls-files`)
and the metadata of all tracked DOCX, and MUST exit non-zero on the
first forbidden identifier. It MUST be part of `tests/run_all.py`.

#### Scenario: the gate runs on a clean tree

- **WHEN** `tests/test_no_pii.py` runs on the published tree
- **THEN** it prints a PASS verdict and exits 0

#### Scenario: an identifier is reintroduced

- **WHEN** any tracked file gains a forbidden identifier
- **THEN** the gate reports the file and the matching token and exits
  non-zero
