# Tasks

## 1. Historical cleanup record

- [x] 1.1 Create a mirror backup before the earlier history-cleanup operation.
- [x] 1.2 Inventory commit identities, prohibited paths and client-data tokens.
- [x] 1.3 Remove prohibited historical customer/local artifacts and normalize
  private author/committer metadata in the prepared repository.
- [x] 1.4 Verify the prepared tree and run its applicable tests.

## 2. Verify the canonical public repository

The earlier export-only procedure does not prove that every current public
branch and tag is clean. This repository-wide verification is required under
the unified public-source policy.

- [ ] 2.1 Inventory every branch and tag currently published on GitHub.
- [ ] 2.2 Scan every commit, tree and blob reachable from every public ref for
  personal data, customer identifiers, secrets and private local paths.
- [ ] 2.3 Confirm that \`openspec/\`, including its active and archived changes,
  remains present in the public source history and contains no prohibited data.
- [ ] 2.4 Inspect author/committer metadata across all public refs for real
  legal names and private e-mail addresses.
- [ ] 2.5 If a confirmed leak is found, prepare a reversible history rewrite,
  obtain explicit user approval, then rewrite and force-push only the affected
  public refs and verify the result.
