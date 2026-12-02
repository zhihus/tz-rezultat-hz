# Design: format-agent-upstream

## Goals / Non-goals

**Goals:** Bootstrap obtains the format-agent from the official upstream at a
pinned commit, verifies the content against a pinned line-ending-invariant
hash, verifies the exact file set, is idempotent, and fails clearly offline.
A fresh public clone bootstraps without any locally pre-placed bundle.

**Non-goals:** changing format-agent licence terms; touching any component
other than the Bootstrap format-agent acquisition; macOS/arm64; publishing.

## Pinned external components (fixed in the sources)

| Component | Value | Authenticity anchor |
|---|---|---|
| format-agent upstream | `https://github.com/KaguraNanaga/format-agent-skill` | official repository |
| format-agent commit | `8dd726caba43953579d386339765b9613ca6bd58` | the commit SHA is the cryptographic anchor |
| format-agent set | 33 files: `main.py` + 31 `core/*.py` + `requirements.txt` | pinned relative-path list |
| format-agent content | `218ee326c08fee9bbd46519bdb50df9f66e34b0e6742822f1e69e91096c8ff7f` | pinned, line-ending-invariant |

Rule: the hash computed after download is **compared** to the pin; it is
never itself proof of authenticity. The pin is derived from the
already-trusted local bundle (see below), not from the download.

## Line endings: why the pin is line-ending-invariant

The previously recorded value `0a373a92…` was the byte-hash of the local
bundle checked out on Windows, i.e. with `CRLF` line endings (10402 `CRLF`
in `core/`). The upstream archive of commit `8dd726ca…` is stored with `LF`
(0 `CRLF`); its byte-hash is `218ee326…`. The two trees are the **same
content**, differing only in line endings — LF-normalized they are
byte-identical and both hash to `218ee326…`.

Content hash definition (the one Bootstrap uses):

```
h = SHA-256
for rel in pinned_list:            # order: main.py, requirements.txt, core/*.py (sorted)
    h.update(rel.encode())
    h.update(SHA-256(file_bytes.replace(b"\r\n", b"\n")).hexdigest().encode())
```

Normalization is applied **only** to line endings and **only** for hashing;
installed bytes are written verbatim. Two independent artefacts — the
trusted local bundle (`CRLF`) and the upstream archive (`LF`) — converge to
`218ee326…` after normalization. That cross-check, plus the commit SHA,
establishes the pin without trusting a post-download value.

## Exact set

`FA_FILES` becomes the explicit pinned 33-entry list of relative paths (no
dynamic `listdir`). Verification:

1. every pinned path exists in the fetched tree — else abort (`отсутствует <rel>`);
2. the fetched tree contains no file outside the pinned list within the
   set's scope (`main.py`, `requirements.txt`, `core/`, and the root-level
   `.py` set) — else abort (`лишний <rel>`);
3. only then is the content hash computed and compared.

`docs/`, `examples/`, `references/`, `LICENSE`, `README*`, `SKILL.md` are
upstream's own files, outside the runtime set, and are not copied.

Two scan modes, because the fetched tree and an installed runtime differ:

- **strict** (`ignore_pycache=False`) — used for the **fetched** set: any
  extra file aborts, honouring “do not ignore extra or missing files”;
- **runtime** (`ignore_pycache=True`) — used for validity checks of the
  **installed** copy (`validate_candidate`, `check_active`, the idempotency
  probe): Python's bytecode cache `core/__pycache__/*.pyc`, which appears
  only if the installed set has been executed, is not part of the source
  set. The same convention the project already uses in `sync_check.py`.

## Acquisition algorithm

```
fetch_format_agent(root, ver_dir, target):
  if installed format-agent in ver_dir already matches the pin: return (no download)
  tarball = <staging>/format-agent-<commit>.tar.gz
  if not present: curl -sSL --fail  https://github.com/<repo>/archive/<commit>.tar.gz -o tarball
     (on failure -> clear error naming the commit; exit 1)
  extract -> <staging>/fa-src/
  scan set; compare to FA_FILES  (missing/extra -> abort)
  hash (CRLF->LF); compare to FA_CONTENT_SHA256  (mismatch -> abort)
  copy the 33 files into <ver_dir>/format-agent/  (bytes verbatim)
  re-verify content hash of the installed copy
```

This runs inside `build_candidate`, after `pip install`, before
`validate_candidate`; the atomic manifest switch is unchanged.

## Manifest

`format_agent` gains the commit:

```json
"format_agent": { "upstream": "https://github.com/KaguraNanaga/format-agent-skill",
                  "commit": "8dd726caba43953579d386339765b9613ca6bd58",
                  "files": 33, "content_sha256": "218ee326…" }
```

## Idempotency

`check_active`/`build_candidate` treat the active runtime's format-agent as
valid when its normalized content hash equals the pin; in that case no
download happens. `--rebuild` forces re-fetch.

## Integration

- `preflight.py`: the work-folder format-agent is deployed from the
  **runtime** (`<ver_dir>/format-agent`), not from a local bundle; if the
  runtime is missing it points at Bootstrap (unchanged rule).
- `SKILL.md` Step 1: Bootstrap fetches the pinned format-agent from upstream
  on first use (no local bundle needed).
- `.gitignore`: the local `bundle/format-agent-skill/` stays ignored; the
  format-agent sources are still not committed.

## Risks / mitigations

- **GitHub auto-archive is not byte-stable** → the pin is on file content
  (extracted files), not on the tarball bytes; only line endings are
  normalized, so the pin is stable.
- **`latest`/branch drift** → the commit SHA is pinned in the sources.
- **Offline first run** → clear error naming the pinned commit; exit 1.
- **Set drift upstream** → re-pin the file list and the content hash
  deliberately; never silently accept a changed set.
