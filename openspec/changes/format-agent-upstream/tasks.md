# Tasks: format-agent-upstream

## 1. Pins and set (bootstrap.py)
- [x] 1.1 Pin the commit `8dd726caba43953579d386339765b9613ca6bd58` and the
      content hash `218ee326c08fee9bbd46519bdb50df9f66e34b0e6742822f1e69e91096c8ff7f`
      (replacing the CRLF value `0a373a92…`); derive the archive URL from the commit.
- [x] 1.2 Replace the dynamic `core/` listing with the explicit pinned
      33-entry `FA_FILES` list of relative paths (`main.py`,
      `requirements.txt`, 31 `core/*.py`).
- [x] 1.3 Make `_fa_content_sha256` normalize line endings `CRLF → LF`
      before hashing (path + normalized content, per file).

## 2. Fetch and verify
- [x] 2.1 Download the commit archive (`curl`, `.part → rename`) into
      `.staging`; keep it as a cache; on failure raise a clear error naming
      the pinned commit (no traceback).
- [x] 2.2 Extract, scan the set and compare it to `FA_FILES`: a missing
      pinned file → abort «отсутствует <rel>»; an unexpected extra file →
      abort «лишний <rel>».
- [x] 2.3 Verify the normalized content hash against the pin; on mismatch
      abort and print both hashes.
- [x] 2.4 Copy the 33 files verbatim into `<ver_dir>/format-agent/` and
      re-verify the installed copy's content hash.
- [x] 2.5 Idempotency: skip the download when the active runtime's
      format-agent already matches the pin.
- [x] 2.6 Manifest: add `format_agent.commit`; keep `files` and
      `content_sha256`.

## 3. Integration
- [x] 3.1 `preflight.py`: deploy the work-folder format-agent from the
      runtime (`<ver_dir>/format-agent`), not from a local bundle; keep the
      «run Bootstrap» path when the runtime is absent.
- [x] 3.2 `SKILL.md` Step 1: Bootstrap fetches the pinned format-agent from
      upstream on first use; no local bundle is needed.
- [x] 3.3 `.gitignore`: unchanged — the local `bundle/format-agent-skill/`
      stays ignored; format-agent sources are not committed.

## 4. Tests (failing first)
- [x] 4.1 Pin test: commit constant and content hash equal the pinned values.
- [x] 4.2 Line endings: the same content as `LF` and as `CRLF` hashes equal.
- [x] 4.3 Set exactness: a missing pinned file aborts; an extra file aborts.
- [x] 4.4 Hash mismatch (one byte changed) aborts the install.
- [x] 4.5 Idempotency: an already verified format-agent is not re-downloaded.
- [x] 4.6 Offline: the fetch fails with a clear message naming the commit
      and exit 1 (no traceback).
- [x] 4.7 The download URL is derived from the pinned commit (not a branch
      or `latest`).

## 5. Verification and closure
- [x] 5.1 Update the mirrors (`конвейер/` and
      `~/.agents/skills/tz-rezultat-hz/`); `sync_check.py` → «чисто».
- [x] 5.2 Full run: `portable/python/python.exe tests/run_all.py`.
- [x] 5.3 Local commit after verification and report (no remote, no push).
