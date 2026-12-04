# Spec Delta

## ADDED Requirements

### Requirement: Public history contains no personal, customer or secret data

No commit, tree or blob reachable from any public branch or tag of the
canonical repository MUST contain personal data, customer identifiers,
customer documents, confidential business material, secrets, private local
paths or unrelated workstation artifacts.

This requirement applies to every public ref, including development branches,
release branches and tags. It includes \`openspec/\` files and their history.
OpenSpec paths MUST be preserved; only sensitive content within them is
sanitized.

#### Scenario: public history is scanned for identifiers

- **WHEN** all blobs reachable from every public ref are scanned for personal,
  customer and secret data
- **THEN** there are zero forbidden matches, including in OpenSpec files

#### Scenario: public history is scanned for paths

- **WHEN** all reachable tree paths are checked
- **THEN** product source, maintainer documentation and \`openspec/\` remain
  available, while prohibited local/customer/workstation paths are absent

### Requirement: Commit metadata does not expose private identity

Author and committer metadata in public history MUST NOT expose a real legal
name, private e-mail address or other private contact details. A project
identity or non-identifying GitHub noreply address MUST be used where
commit metadata needs to be normalized.

#### Scenario: commit identities are inspected

- **WHEN** author and committer names and e-mail addresses are listed for all
  public refs
- **THEN** no real legal name or private e-mail address is present

### Requirement: History rewrite is backed up, approved and verified

Before rewriting any published history, a mirror backup MUST be created and
the user MUST explicitly approve the rewrite and its force-push. After the
rewrite, all public refs MUST be rescanned for prohibited content and paths;
the product tree and OpenSpec history MUST be verified as retained.

#### Scenario: a rewrite goes wrong

- **WHEN** the rewritten public tree loses required product or OpenSpec files
- **THEN** the operation is stopped and the backup is used to restore the
  intended public source tree before publication continues

#### Scenario: a rewrite is verified

- **WHEN** the history rewrite is finished
- **THEN** all public refs pass the privacy/path scan, required product and
  OpenSpec content remains reachable, and the resulting SHAs are reported
