# Proposal: pii-gate-fixture-parity

## Why

The approved synthetic contacts in `sanitize-identifiers/design.md` are not
fully represented in the privacy gate's exact allow-lists. In addition, the
W05 platform-tools test embeds absolute Windows paths in mocked executable
results, causing the repository path scanner to report test fixtures as local
paths.

## What Changes

- Allow the two exact synthetic contacts already approved by
  `sanitize-identifiers`.
- Add self-checks proving these exact values are accepted while other
  syntactically valid e-mail and phone values remain detectable.
- Make PowerShell/WScript mocks path-independent by returning executable
  names, while asserting that the names remain visible in checker output.

## Non-Goals

- Do not weaken or broaden the e-mail, phone or local-path detection rules.
- Do not add path exemptions or directory-level exclusions.
- Do not change W05/W06 runtime behavior or skill files.
