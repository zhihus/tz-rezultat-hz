# Tasks

## 1. Gate first (TEST FIRST)

- [ ] 1.1 \`tests/test_no_pii.py\`: scan every tracked file from
  \`git ls-files\`, including all \`openspec/\` files, for forbidden
  customer/personal identifiers and private local paths.
- [ ] 1.2 Inspect creator/last-modified-by and other relevant metadata in
  every tracked DOCX; exit non-zero on a forbidden identifier.
- [ ] 1.3 Register the gate in \`tests/run_all.py\`; prove it detects a
  synthetic forbidden token and passes on a clean public tree.

## 2. Sanitize the product

- [ ] 2.1 Replace customer-specific examples in the skill with generic
  synthetic wording.
- [ ] 2.2 Remove customer provenance and real sample filenames from the
  bundled style layer; use generic fixture codes.
- [ ] 2.3 Replace identifying sample filenames and document codes in
  product documentation.
- [ ] 2.4 Remove customer-specific comments and local workspace references
  from scripts.
- [ ] 2.5 Keep the canonical product mirrors synchronized.

## 3. Sanitize tests and specifications

- [ ] 3.1 Replace customer identifiers in tests with distinct synthetic
  fixture values.
- [ ] 3.2 Scan OpenSpec proposals, designs, task lists, base specifications
  and archived changes; sanitize any identifying or confidential content.

## 4. Verify and commit

- [ ] 4.1 Run \`tests/test_no_pii.py\`; verify OpenSpec is included in the scan.
- [ ] 4.2 Scan tracked DOCX metadata and confirm the full suite remains at
  its established baseline.
- [ ] 4.3 Run \`openspec validate sanitize-identifiers --strict\` and commit
  under the repository commit rules.
