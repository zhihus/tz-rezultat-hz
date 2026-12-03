# Spec Delta

## ADDED Requirements

### Requirement: The repository carries a free license

The repository MUST contain a `LICENSE` file with the full MIT license
text. The copyright holder MUST NOT be a natural person's name (personal
data MUST NOT be published); it MUST be the collective
«tz-rezultat-hz contributors».

#### Scenario: the license file is inspected

- **WHEN** `LICENSE` is read
- **THEN** it contains the MIT text and the holder line «tz-rezultat-hz
  contributors», with no personal name

### Requirement: Third-party components are disclosed

The repository MUST contain a `THIRD-PARTY.md` that lists every
third-party component, its license, and whether it is redistributed by
the repository or installed separately. Components whose license forbids
redistribution (PyMuPDF — AGPL; `format-agent-skill` — PolyForm
Noncommercial) MUST be documented as externally installed prerequisites,
never vendored.

#### Scenario: a third-party dependency is examined

- **WHEN** `THIRD-PARTY.md` is read
- **THEN** each runtime dependency (python-docx, PyMuPDF, lxml, pywin32,
  python-build-standalone) and each non-free component has a row stating
  its license and its distribution mode

### Requirement: The README states the license

`README.md` MUST contain a `## License` section naming MIT and pointing
to `THIRD-PARTY.md`.

#### Scenario: a reader looks for the license

- **WHEN** a reader opens `README.md`
- **THEN** a `## License` section names MIT and links `THIRD-PARTY.md`
