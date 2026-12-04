# Purge sensitive data from public Git history

## Why

The canonical GitHub repository is public, and every pushed branch, tag,
commit and reachable Git object is publicly accessible. The privacy rule
therefore applies to the complete public history, not merely to the current
working tree or a release package.

Historical content may include customer documents, customer identifiers,
personal contact details, local workspace paths, private author/committer
metadata, runtime binaries or unrelated workstation files. These materials
must not remain reachable from public refs. Normative OpenSpec content is
allowed and must be retained, provided it contains no personal/customer data.

## What Changes

- Inspect every public branch and tag and all commits/trees/blobs reachable
  from those refs.
- Remove prohibited customer, personal, secret, local and unrelated artifacts
  from history. Preserve \`openspec/\` and its history; do not treat it as a
  prohibited path.
- Scrub personal/customer identifiers and secrets from text blobs and
  document metadata.
- Ensure author/committer metadata does not expose a real legal name or
  private e-mail address. Use a project identity or a non-identifying
  GitHub noreply address.
- If a public ref contains prohibited data, prepare a history rewrite and
  obtain explicit approval before force-pushing rewritten public history.
- Verify the resulting public refs and reachable objects after cleanup.

## Capabilities

- \`public-distribution\` (MODIFIED): the complete public Git history contains
  no personal/customer data, secrets or prohibited local artifacts, while
  public OpenSpec history remains available.

## Impact

A history rewrite changes commit SHAs and requires collaborators to update
or reclone affected branches. It is not a routine publication step and must
be performed only when a confirmed leak requires it and the user approves it.

The policy applies to the single canonical public repository
\`zhihus/tz-rezultat-hz\`; there is no separate export repository whose history
is cleaned instead of the source repository.
