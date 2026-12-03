# Proposal: format-agent-upstream

## Why

The Bootstrap installs the format-agent into the runtime by copying a local
bundle at `<skill>/bundle/format-agent-skill/`. That bundle is git-ignored
and is absent in a fresh public clone: format-agent is a third-party
component (PolyForm Noncommercial) and is not redistributed with the repo.
A fresh clone therefore fails at the format-agent step — `copy_format_agent`
raises `FileNotFoundError` and the run ends with an unhelpful "build failed"
message — and there is no documented way to obtain the bundle.

The format-agent MUST instead be fetched from its official upstream at a
pinned commit, with the content verified against a pinned hash. This is the
same authenticity discipline already applied to the pinned
python-build-standalone: a pre-pinned value in the sources, never a hash
computed after download taken as proof of authenticity.

## What Changes

- **Pinned upstream source.** `bootstrap.py` fetches the format-agent from
  the official repository at the commit
  `8dd726caba43953579d386339765b9613ca6bd58` — never a branch, never
  `latest` — as the source archive generated for that commit. The commit SHA
  is stored in the sources and the download URL is derived from it.
- **Pinned content hash.** The fetched 33-file set (`main.py`,
  `core/*.py`, `requirements.txt`) MUST hash to
  `218ee326c08fee9bbd46519bdb50df9f66e34b0e6742822f1e69e91096c8ff7f`. On
  mismatch the install is refused. The hash is computed over each file's
  relative path and its content with line endings normalized `CRLF → LF`.
- **Exact set.** The set of files and their relative paths MUST equal the
  pinned 33-entry list. A missing pinned file and an unexpected extra file
  both abort the install. Files outside the set are not copied.
- **No content rewriting.** Line endings are normalized for hashing only;
  installed file bytes are otherwise untouched.
- **Idempotency.** An already installed, pin-verified format-agent is not
  re-downloaded.
- **Offline is a clear error.** With no network the fetch stops with a
  message naming the pinned commit, exit 1, no traceback.
- `bootstrap.py`, `preflight.py`, `SKILL.md` and the tests are updated to
  the new flow. The format-agent sources remain excluded from the repo.

## Out of scope

- The third-party license terms (unchanged; the component stays
  non-redistributed).
- Components other than the Bootstrap format-agent acquisition.
- macOS / arm64 (win-x64 and linux-x64 only).
- Publishing, remote, push.
