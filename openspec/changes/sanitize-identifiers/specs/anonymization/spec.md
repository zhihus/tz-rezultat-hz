# Spec Delta

## ADDED Requirements

### Requirement: Public tracked files contain no customer or personal identifiers

Every tracked file in the canonical public repository MUST be free of real
customer identifiers, personal names, private contact details, customer
document codes, private local paths and confidential customer-specific
content. This includes all files under \`openspec/\`; no tracked path is
exempt because it is development documentation.

Examples and fixtures MUST use clearly synthetic placeholders that do not
preserve identifying combinations from real material.

#### Scenario: a tracked OpenSpec file contains an identifier

- **WHEN** an OpenSpec proposal, design, task list or specification contains
  a real customer/personal identifier or confidential customer detail
- **THEN** the privacy gate fails and the file MUST be sanitized

#### Scenario: a test needs several document codes

- **WHEN** a fixture needs more than one document code
- **THEN** it uses distinct generic codes that do not reproduce a real
  customer's numbering format

### Requirement: Tracked DOCX metadata is anonymous

Every tracked DOCX MUST NOT carry personal names, private e-mail addresses or
customer organization identifiers in \`docProps/core.xml\` or
\`docProps/app.xml\`. A generic project identity or empty metadata is allowed.

#### Scenario: a shipped DOCX has identifying metadata

- **WHEN** a tracked DOCX contains a personal or customer identifier in its
  creator, last-modified-by or application metadata
- **THEN** the anonymization gate fails

### Requirement: The anonymization gate scans all tracked files

\`tests/test_no_pii.py\` MUST scan all tracked files using \`git ls-files\`,
including \`openspec/\`, and MUST inspect metadata of every tracked DOCX.
It MUST be part of \`tests/run_all.py\` and exit non-zero when forbidden
identifying content is detected.

#### Scenario: the gate runs on a clean public tree

- **WHEN** \`tests/test_no_pii.py\` runs on the public source repository
- **THEN** it prints a PASS verdict and exits 0

#### Scenario: an identifier is reintroduced into OpenSpec

- **WHEN** a tracked OpenSpec file gains a forbidden identifier
- **THEN** the gate reports the file and matching token and exits non-zero
