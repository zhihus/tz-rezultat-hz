# Spec Delta

## ADDED Requirements

### Requirement: format-agent is fetched from a pinned upstream commit

Bootstrap MUST obtain the format-agent from its official upstream repository
(`https://github.com/KaguraNanaga/format-agent-skill`) at the pinned commit
`8dd726caba43953579d386339765b9613ca6bd58` — never a branch, a tag, or
`latest`. The pinned commit SHA MUST live in the sources, and the download
URL MUST be derived from it.

#### Scenario: pinned commit is requested
- **WHEN** Bootstrap fetches the format-agent
- **THEN** it requests the source archive of commit
  `8dd726caba43953579d386339765b9613ca6bd58` and nothing else — no branch,
  no `latest`

#### Scenario: the commit is pinned in the sources
- **WHEN** the pinned commit constant is read from the sources
- **THEN** it equals `8dd726caba43953579d386339765b9613ca6bd58`

### Requirement: format-agent content is verified against a pinned hash

Bootstrap MUST verify the fetched format-agent against the pinned
content-SHA-256
`218ee326c08fee9bbd46519bdb50df9f66e34b0e6742822f1e69e91096c8ff7f`. The
hash MUST be computed over the relative path of each file in the set and
that file's content with line endings normalized `CRLF → LF`. On mismatch
Bootstrap MUST refuse the install and MUST NOT switch the runtime.

#### Scenario: the hash matches
- **WHEN** the fetched set hashes to the pinned value
- **THEN** the install proceeds

#### Scenario: the hash differs
- **WHEN** any byte of any file differs from the pinned content
- **THEN** the install is refused, naming the computed and the pinned hash

#### Scenario: line endings do not change the hash
- **WHEN** the same content is presented once with `LF` and once with `CRLF`
  line endings
- **THEN** both hash to the pinned value — only line endings are normalized,
  no other content change is applied

### Requirement: format-agent file set is exact

Bootstrap MUST verify the fetched set against the pinned 33-entry list of
relative paths (`main.py`, `requirements.txt`, and the `core/*.py` files).
A missing pinned file and an unexpected extra file MUST both abort the
install, naming the offending path. Files outside the 33-entry set MUST NOT
be copied into the runtime.

#### Scenario: a pinned file is missing
- **WHEN** one pinned file is absent from the fetched set
- **THEN** the install is refused and the missing relative path is named

#### Scenario: an extra file appears
- **WHEN** the fetched set contains a file that is not in the pinned list
- **THEN** the install is refused and the extra relative path is named

#### Scenario: installed bytes are not rewritten
- **WHEN** a file is installed into the runtime
- **THEN** its bytes are identical to the fetched file — line endings are
  normalized for hashing only, never written back

### Requirement: format-agent install is idempotent

Bootstrap MUST NOT re-download the format-agent when the active runtime
already carries a format-agent whose content matches the pinned hash.

#### Scenario: already installed and verified
- **WHEN** the active runtime's format-agent matches the pinned hash
- **THEN** Bootstrap does not download it again

#### Scenario: installed but not matching
- **WHEN** the installed format-agent does not match the pinned hash
- **THEN** Bootstrap fetches and verifies it again

### Requirement: format-agent fetch fails clearly without network

When the format-agent cannot be fetched (no network, unreachable host, HTTP
error) Bootstrap MUST stop with a clear message that names the pinned commit
and the cause, and MUST exit non-zero without a Python traceback.

#### Scenario: no network
- **WHEN** the fetch fails because the host is unreachable
- **THEN** Bootstrap prints a clear error naming the pinned commit and exits
  1

### Requirement: format-agent sources are not redistributed

The format-agent sources MUST NOT be committed to the public repository;
Bootstrap fetches them at install time. A repository clone MUST NOT carry a
copy of the format-agent sources.

#### Scenario: fresh clone
- **WHEN** the repository is cloned
- **THEN** it contains no format-agent sources, and Bootstrap fetches them
  from the pinned commit instead
