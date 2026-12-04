# Tasks

## 1. Public source scope: remove non-public material

- [x] 1.1 Move real customer sample documents and related customer material
  out of the tracked repository; do not replace them with renamed real data.
- [x] 1.2 Move or untrack temporary, generated, presentation and local
  workstation artifacts.
- [x] 1.3 Untrack the setup-generated runtime while keeping setup scripts.
- [x] 1.4 Untrack unrelated sibling skills and workstation commands.
- [x] 1.5 Untrack third-party bundles that cannot be redistributed; keep
  project-owned, license-compatible components.
- [x] 1.6 Keep product documentation and remove project/customer-specific
  working studies that are not suitable for public use.

## 2. Ignore and attribute rules

- [ ] 2.1 \`.gitignore\`: exclude approved local/generated paths. MUST NOT add
  \`/openspec/\`, \`/references/\`, \`/examples/\` or \`/конвейер/\` to the ignore
  list. OpenSpec remains publicly tracked; no release-package allowlist is
  applied to the GitHub source repository.
- [x] 2.2 \`.gitattributes\`: define text normalization and binary document
  formats.
- [x] 2.3 \`sync_check.py\`: ignore only the setup-generated runtime and
  mirror the check changes to the supported product mirrors.

## 3. Public project identity

- [ ] 3.1 Remove customer identifiers, private/local paths and local
  workstation details from \`AGENTS.md\` and other public context files.
- [x] 3.2 \`llms.txt\`: use the product identity and remove customer-specific
  or non-published directory references.
- [x] 3.3 \`README.md\`: describe the product and point to public product docs
  and synthetic examples.

## 4. Verify and commit

- [x] 4.1 Verify that tracked files contain only maintained project material,
  including \`openspec/\`, and no known customer/local artifacts.
- [x] 4.2 Verify supported mirrors and run the applicable test suite.
- [x] 4.3 Run \`openspec validate public-repo-scope --strict\`; commit the
  specification changes under the repository commit rules.

## Note

The source repository and a user-facing release package are separate
deliverables, not separate Git repositories. OpenSpec remains tracked and
public on GitHub. A release package may omit OpenSpec because it is not
required by product users; that exclusion has no effect on repository
visibility or history.
