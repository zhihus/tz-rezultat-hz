# Design: public-repo-scope

## Context

The project is developed in a public GitHub repository. Development
specifications and the history of design decisions must remain available
online for review by the user and agents. Real customer material, local
artifacts and non-redistributable components must not enter the public tree.

The repository and a user-facing release package serve different purposes:
the repository supports development and maintenance; the package contains
only what a product user needs. This distinction does not create a second
Git repository or make development files private.

## Decisions

### D1. Move or untrack sensitive/local material, do not publish it

Real customer documents and personal/customer data are removed from the
tracked tree. Local runtime, generated output and workstation artifacts are
ignored or untracked. Existing local source files are preserved when required
by the project's file-retention rules; their presence on a developer's disk
does not authorize publication.

### D2. One public source repository retains OpenSpec

\`zhihus/tz-rezultat-hz\` is the canonical public source repository.
\`openspec/\` remains tracked and visible on GitHub, including active changes
and archived history. The root \`.gitignore\` MUST NOT exclude it.

A release ZIP may omit OpenSpec and maintainer-only files because they are
not needed by product users. This is a package-content decision only; it
MUST NOT remove OpenSpec from GitHub, create a second source repository,
or rewrite source history to hide development work.

### D3. Runtime is setup-generated

The portable runtime is restored by the platform setup scripts from pinned
upstream distributions and project requirements. Runtime binaries are not
committed to Git.

### D4. Third-party bundles follow their licenses

Components that cannot be redistributed under their licenses remain external
prerequisites and are documented as such. Project-owned components with
compatible licenses remain in the repository.

### D5. Mirror checks ignore setup-generated runtime

\`sync_check.py\` compares the canonical skill tree against its supported
mirrors while ignoring only the setup-generated runtime and other explicitly
local/generated content. OpenSpec is outside the skill-mirror comparison but
remains tracked by Git.

## Risks

- A fresh clone requires network access to install the runtime; this is
  already part of the documented setup.
- Removing non-redistributable bundles changes behavior when their external
  prerequisites are absent; this is documented as a prerequisite.
- Because all pushed branches are public, every OpenSpec change and commit
  must pass the privacy review before push.
