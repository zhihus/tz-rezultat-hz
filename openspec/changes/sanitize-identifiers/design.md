# Design: sanitize-identifiers

## Context

Customer identifiers can survive in prose, test fixtures, source comments,
style provenance and development specifications even after real sample
documents are removed. Since all pushed branches are public, every tracked
OpenSpec file is part of the public information surface and must follow the
same privacy policy as product code and documentation.

## Decisions

### D1. Use clearly synthetic placeholders

Use generic placeholders that cannot be mistaken for real customer data:
\`Организация-А\`, \`[ФИО]\`, \`DOC-0001\`, \`+7 (000) 000-00-00\` and
\`noreply@example.invalid\`. Do not copy real customer names, document codes,
phone numbers, e-mail addresses or combinations of details into examples.

### D2. Customer document codes are identifiers too

Replace customer-specific document codes with generic fixture identifiers.
Where a test distinguishes multiple files by code, use distinct sequential
synthetic codes that do not preserve the customer's numbering scheme.

### D3. Keep method, remove customer provenance

Public style and method documentation may describe reusable writing rules.
It MUST NOT reveal the source customer's identity, actual sample filenames,
organization-specific wording or identifying business context.

### D4. The gate scans every tracked file, including OpenSpec

\`git ls-files\` defines the set of current repository files checked by the
privacy gate. The scan MUST include \`openspec/\`, product docs, tests,
scripts, references and other tracked text. It MUST NOT treat OpenSpec as
private or exempt.

Only genuinely local/ignored artifacts (for example, \`temp/\` and the
setup-generated runtime) are outside the tracked-file scan. A separate
history scan covers all publicly reachable refs and historical blobs.

### D5. The gate also reads document metadata

Text scanning alone can miss identifying metadata such as document creator
and last-modified-by fields. Every tracked DOCX must be checked for personal
names, e-mail addresses and organization-specific identifiers in its metadata.

## Verification

- The privacy test reports PASS only when all tracked files and tracked DOCX
  metadata are free of forbidden identifiers.
- A deliberate synthetic test fixture proves that the gate detects an
  introduced forbidden token.
- OpenSpec files are included in the scan; no path-level exemption is added.
