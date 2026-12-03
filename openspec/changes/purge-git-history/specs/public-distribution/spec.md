# Spec Delta

## ADDED Requirements

### Requirement: Published history carries no customer or personal data

No commit, tree, or blob reachable from any published ref MUST contain
customer identifiers (customer and contractor names, their domains,
phone numbers, document codes, working-folder names) or personal data
(author's name and e-mail), and no non-product path (client samples,
archives, run artifacts, generated reports, the portable runtime,
sibling skills, non-free bundles) MUST be reachable.

#### Scenario: the history is scanned for identifiers

- **WHEN** every blob reachable from `--all` is scanned for the deny
  tokens
- **THEN** there are zero matches

#### Scenario: the history is scanned for paths

- **WHEN** `git rev-list --all --objects` is filtered by the non-product
  path list
- **THEN** only product paths remain

### Requirement: Every commit carries the neutral identity

Every author and committer in the published history MUST be the neutral
identity `tz-rezultat-hz <info@example.com>`; no
commit MUST carry the author's real name or personal e-mail.

#### Scenario: the identities are listed

- **WHEN** `git log --all --format='%an <%ae>' | sort -u` is run
- **THEN** exactly one line is printed, the neutral identity

### Requirement: The history rewrite is reversible and verified

Before rewriting, a mirror backup MUST be created outside the published
tree. After rewriting, the working tree MUST match the pre-rewrite tree,
the test suite MUST pass, the mirror check MUST print «чисто», and no
object larger than 50 MB MUST remain.

#### Scenario: a rewrite goes wrong

- **WHEN** the rewritten tree differs from the backup's tree in an
  unintended way
- **THEN** the missing product paths are restored from the backup and
  re-committed

#### Scenario: the rewrite is verified

- **WHEN** the rewrite is finished
- **THEN** the tracked-file count matches the pre-rewrite count (156),
  `tests/run_all.py` prints PASS, and `sync_check.py` prints «чисто»
