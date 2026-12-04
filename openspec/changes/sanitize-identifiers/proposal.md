# Proposal: sanitize-identifiers

## Why

Public project files and development documentation must not preserve real
customer or personal identifiers. Identifying content can survive outside
sample documents: in examples, comments, fixture names, style descriptions,
OpenSpec proposals and generated document metadata. Replacing an obvious name
is insufficient when document codes, contact details or surrounding context
still identify the source.

The privacy gate must cover the entire tracked repository, including
\`openspec/\`, rather than only the files included in a user-facing release.

## What Changes

- Replace real customer and personal identifiers in tracked text with
  non-identifying synthetic placeholders.
- Replace customer-specific document codes with generic, non-attributable
  fixture codes while preserving distinctions required by tests.
- Remove real sample filenames and customer-specific provenance from public
  style and method documentation.
- Remove private local workspace paths and machine-specific details.
- Add an automated privacy gate that scans all tracked files and relevant
  document metadata, including OpenSpec artifacts.
- Keep the same privacy rule for current files and publicly reachable history;
  history scanning and cleanup are specified by \`purge-git-history\`.

## Capabilities

- \`anonymization\` (new): public repository content is free of identifying
  customer/personal data and this is enforced by automated checks.

## Impact

- Product skill, references, style layer, scripts, product tests and mirrors.
- OpenSpec proposals, designs, tasks and specifications where identifying
  information appears.
- New privacy test and its registration in the aggregate test runner.

Only identifying content changes; product behavior and test intent remain
unchanged.
