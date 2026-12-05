# -*- coding: utf-8 -*-
"""W06: same-run Phase A -> Phase B handoff contract.

Verifies: run_id format (32 lowercase hex), sidecar path/schema/fields,
atomic write, payload_sha256 checksum, expiry <= 4h, single [PHASE_A_HANDOFF]
stdout line, validation (missing/malformed/checksum/expired/work/host/deps/build),
stable-row reuse only (never session-bound), session-mismatch flag,
fail-closed on write failure, sidecar cleanup, never-fail paths.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


TMP = tempfile.mkdtemp(prefix="handoff-test-")
WORK = os.path.join(TMP, "work")
os.makedirs(WORK, exist_ok=True)
ARGS = SimpleNamespace(work=WORK)


def _recompute_checksum(body):
    pre = {k: v for k, v in body.items() if k != "payload_sha256"}
    body["payload_sha256"] = preflight._sha256_text(preflight._canonical_json(pre))
    return body


def _write_sidecar(body):
    base = preflight._handoff_sidecar_path(body["run_id"])
    os.makedirs(os.path.dirname(base), exist_ok=True)
    with open(base, "w", encoding="utf-8") as f:
        f.write(json.dumps(body, ensure_ascii=False, indent=2))
    return base


# --- 1. run_id format: 32 lowercase hex; distinct across builds ---
preflight._reset_results()
preflight._register(preflight._OK, "runtime", required=False)
body, created, expires = preflight._build_handoff_body(ARGS)
run("run-id-format", preflight._HANDOFF_RUN_RE.fullmatch(body["run_id"]) is not None)
body2, _, _ = preflight._build_handoff_body(ARGS)
run("run-id-distinct", body2["run_id"] != body["run_id"])
run("schema-field", body["schema"] == preflight.HANDOFF_SCHEMA)
run("expiry-ttl-4h",
    (expires - created).total_seconds() == preflight.HANDOFF_MAX_TTL_SECONDS
    and expires > created)
run("payload-checksum-selfconsistent",
    preflight._sha256_text(preflight._canonical_json(
        {k: v for k, v in body.items() if k != "payload_sha256"})) == body["payload_sha256"])

# --- 2. sidecar write/read round-trip ---
ok, err = preflight._write_handoff(body)
run("write-ok", ok)
path = preflight._handoff_sidecar_path(body["run_id"])
run("sidecar-exists", os.path.isfile(path))
with open(path, "rb") as f:
    loaded = json.loads(f.read().decode("utf-8"))
run("sidecar-schema", loaded.get("schema") == preflight.HANDOFF_SCHEMA)
run("sidecar-run-id", loaded.get("run_id") == body["run_id"])
run("sidecar-has-checks", isinstance(loaded.get("checks"), list) and len(loaded["checks"]) >= 1)
run("sidecar-no-raw-work-path",
    WORK not in json.dumps(loaded, ensure_ascii=False))

# --- 3. single [PHASE_A_HANDOFF] stdout line ---
preflight._reset_results()
preflight._register(preflight._OK, "runtime", required=False)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    ok, err = preflight._emit_handoff(ARGS)
txt = buf.getvalue()
lines = [ln for ln in txt.splitlines() if ln.startswith("[PHASE_A_HANDOFF]")]
run("emit-ok", ok)
run("emit-single-line", len(lines) == 1)
run("emit-line-format",
    lines and "run_id=" in lines[0] and "expires_at_utc=" in lines[0] and "\n" not in lines[0])
run("emit-sidecar-written", os.path.isfile(preflight._handoff_sidecar_path(
    lines[0].split("run_id=", 1)[1].split(" ", 1)[0])) if lines else False)

# --- 4. validation: missing ---
run("validate-missing",
    preflight._validate_handoff("0" * 32, WORK)[0] == "missing")

# --- 5. validation: malformed run_id ---
run("validate-malformed-run-id",
    preflight._validate_handoff("not-hex", WORK)[0] == "malformed")

# --- 6. validation: tampered checksum ---
tampered = json.loads(json.dumps(loaded))
tampered["checks"][0]["verdict"] = "FAIL"
_write_sidecar(tampered)
run("validate-checksum",
    preflight._validate_handoff(tampered["run_id"], WORK)[0] == "checksum")

# --- 7. validation: expired (checksum recomputed) ---
import datetime
expired = json.loads(json.dumps(loaded))
old = (datetime.datetime.now(datetime.timezone.utc)
       - datetime.timedelta(hours=5))
expired["created_at_utc"] = old.strftime("%Y-%m-%dT%H:%M:%S") + "Z"
expired["expires_at_utc"] = (old + datetime.timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%S") + "Z"
_write_sidecar(_recompute_checksum(expired))
run("validate-expired",
    preflight._validate_handoff(expired["run_id"], WORK)[0] == "expired")

# --- 8. validation: wrong work root (checksum recomputed) ---
wrong = json.loads(json.dumps(loaded))
wrong["work_root_sha256"] = preflight._sha256_text("some-other-work")
_write_sidecar(_recompute_checksum(wrong))
run("validate-wrong-work",
    preflight._validate_handoff(wrong["run_id"], WORK)[0] == "work")

# --- 9. validation: clean round-trip ---
clean = json.loads(json.dumps(loaded))
_write_sidecar(clean)
run("validate-ok",
    preflight._validate_handoff(clean["run_id"], WORK)[0] == "ok")

# --- 10. reuse: stable rows only, session-bound revalidated ---
reuse_body = json.loads(json.dumps(loaded))
reuse_body["checks"] = [
    {"id": "settings", "verdict": preflight._OK, "requiredness": False,
     "marker": "stable",
     "input_fingerprint": preflight._check_input_fingerprint(
         {"name": "settings", "status": preflight._OK, "required": False}, WORK)},
    {"id": "Unica session", "verdict": preflight._OK, "requiredness": False,
     "marker": "revalidate", "input_fingerprint": "x"},
    {"id": "проект", "verdict": preflight._FAIL, "requiredness": True,
     "marker": "stable", "input_fingerprint": "x"},
]
_write_sidecar(_recompute_checksum(reuse_body))
preflight._reset_results()
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    reused, sess_mismatch, _skipped = preflight._reuse_stable_rows(reuse_body, WORK)
run("reuse-count", reused == 1)
run("reuse-skips-revalidate",
    not any(r["name"] == "Unica session" for r in preflight._RESULTS))
run("reuse-skips-fail",
    not any(r["name"] == "проект" for r in preflight._RESULTS))

# --- 11. session mismatch flag ---
reuse_body2 = json.loads(json.dumps(reuse_body))
reuse_body2["session_id_sha256"] = preflight._sha256_text("sess_other-0000")
with mock.patch.dict(os.environ, {"ZCODE_SESSION_ID": "sess_current"}):
    _reused2, sess_mismatch2, _skipped2 = preflight._reuse_stable_rows(reuse_body2, WORK)
run("session-mismatch-flag", sess_mismatch2 is True)

# --- 12. emit failure is fail-closed (no stdout line) ---
with mock.patch.object(preflight, "_write_handoff",
                       return_value=(False, "boom")):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok2, err2 = preflight._emit_handoff(ARGS)
run("emit-failure-failclosed", ok2 is False and "[PHASE_A_HANDOFF]" not in buf.getvalue())

# --- 13. cleanup removes sidecar + dir ---
preflight._cleanup_handoff(reuse_body["run_id"])
run("cleanup-sidecar", not os.path.isfile(preflight._handoff_sidecar_path(reuse_body["run_id"])))

# --- 14. cleanup is best-effort on missing run ---
try:
    preflight._cleanup_handoff("0" * 32)
    run("cleanup-missing-ok", True)
except Exception:
    run("cleanup-missing-ok", False)


# --- 15/16. cleanup safety: invalid run_id never touches the filesystem ---
sentinel_dir = tempfile.mkdtemp(prefix="handoff-sentinel-")
sentinel = os.path.join(sentinel_dir, "phase-a.json")
with open(sentinel, "w", encoding="utf-8") as f:
    f.write("keep-me")
bad_ids = [
    "../evil",                                  # traversal
    os.path.join(TMP, "evil"),                  # absolute path
    "a" * 31,                                   # short
    "g" * 32,                                   # non-hex
    ("b" * 31) + "\n",                          # trailing newline
    "c" * 32 + " ",                             # trailing space
]
for bad in bad_ids:
    preflight._cleanup_handoff(bad)
run("cleanup-invalid-run-id-safe", os.path.isfile(sentinel))

# --- 17/18. strict TTL: > 4h rejected / created in future / expires <= created ---
ttl_body = json.loads(json.dumps(loaded))
c = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)
ttl_body["created_at_utc"] = c.strftime("%Y-%m-%dT%H:%M:%S") + "Z"
ttl_body["expires_at_utc"] = (c + datetime.timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S") + "Z"
_write_sidecar(_recompute_checksum(ttl_body))
run("validate-ttl-over-4h",
    preflight._validate_handoff(ttl_body["run_id"], WORK)[0] == "malformed")

future_body = json.loads(json.dumps(loaded))
f_dt = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
future_body["created_at_utc"] = f_dt.strftime("%Y-%m-%dT%H:%M:%S") + "Z"
future_body["expires_at_utc"] = (f_dt + datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S") + "Z"
_write_sidecar(_recompute_checksum(future_body))
run("validate-created-future",
    preflight._validate_handoff(future_body["run_id"], WORK)[0] == "future")

badttl_body = json.loads(json.dumps(loaded))
c2 = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") + "Z"
badttl_body["created_at_utc"] = c2
badttl_body["expires_at_utc"] = c2
_write_sidecar(_recompute_checksum(badttl_body))
run("validate-expires-le-created",
    preflight._validate_handoff(badttl_body["run_id"], WORK)[0] == "malformed")

# --- 19. wrong host / deps / build (checksum recomputed) ---
for key, kind in (("host_fingerprint_sha256", "host"),
                  ("deps_sha256", "deps"),
                  ("preflight_build_sha256", "build")):
    w = json.loads(json.dumps(loaded))
    w[key] = "0" * 64
    _write_sidecar(_recompute_checksum(w))
    run("validate-wrong-%s" % kind,
        preflight._validate_handoff(w["run_id"], WORK)[0] == kind)

# --- 20. missing mandatory fields / bad checks structure ---
missing_created = json.loads(json.dumps(loaded))
del missing_created["created_at_utc"]
_write_sidecar(_recompute_checksum(missing_created))
run("validate-missing-created",
    preflight._validate_handoff(missing_created["run_id"], WORK)[0] == "malformed")

bad_checks = json.loads(json.dumps(loaded))
bad_checks["checks"] = "notalist"
_write_sidecar(_recompute_checksum(bad_checks))
run("validate-bad-checks-type",
    preflight._validate_handoff(bad_checks["run_id"], WORK)[0] == "malformed")

bad_row = json.loads(json.dumps(loaded))
bad_row["checks"][0]["requiredness"] = "yes"
_write_sidecar(_recompute_checksum(bad_row))
run("validate-bad-row-requiredness",
    preflight._validate_handoff(bad_row["run_id"], WORK)[0] == "malformed")

bad_marker = json.loads(json.dumps(loaded))
bad_marker["checks"][0]["marker"] = "maybe"
_write_sidecar(_recompute_checksum(bad_marker))
run("validate-bad-marker",
    preflight._validate_handoff(bad_marker["run_id"], WORK)[0] == "malformed")

dup_id = json.loads(json.dumps(loaded))
dup_id["checks"] = [dict(dup_id["checks"][0]), dict(dup_id["checks"][0])]
_write_sidecar(_recompute_checksum(dup_id))
run("validate-duplicate-id",
    preflight._validate_handoff(dup_id["run_id"], WORK)[0] == "malformed")

# --- 21. input change -> no reuse; unchanged inputs -> reuse ---
runtime_fp = preflight._check_input_fingerprint(
    {"name": "settings", "status": preflight._OK, "required": False}, WORK)
if runtime_fp:
    chg = json.loads(json.dumps(loaded))
    chg["checks"] = [{"id": "settings", "verdict": preflight._OK,
                      "requiredness": False, "marker": "stable",
                      "input_fingerprint": "tampered-" + runtime_fp}]
    _write_sidecar(_recompute_checksum(chg))
    preflight._reset_results()
    with contextlib.redirect_stdout(io.StringIO()):
        r0, s0, sk0 = preflight._reuse_stable_rows(chg, WORK)
    run("input-change-no-reuse", r0 == 0 and sk0 == ["settings"])

    okb = json.loads(json.dumps(loaded))
    okb["checks"] = [{"id": "settings", "verdict": preflight._OK,
                      "requiredness": False, "marker": "stable",
                      "input_fingerprint": runtime_fp}]
    _write_sidecar(_recompute_checksum(okb))
    preflight._reset_results()
    with contextlib.redirect_stdout(io.StringIO()):
        r1, s1, sk1 = preflight._reuse_stable_rows(okb, WORK)
    run("unchanged-inputs-reuse", r1 == 1 and not sk1)
else:
    run("input-change-no-reuse", False)
    run("unchanged-inputs-reuse", False)

# --- 22. session-bound revalidated in a new session; never reused ---
sess_body = json.loads(json.dumps(loaded))
sess_body["checks"] = [{"id": "Unica session", "verdict": preflight._OK,
                        "requiredness": False, "marker": "revalidate",
                        "input_fingerprint": "x"}]
sess_body["session_id_sha256"] = preflight._sha256_text("sess_old")
_write_sidecar(_recompute_checksum(sess_body))
with mock.patch.dict(os.environ, {"ZCODE_SESSION_ID": "sess_new"}):
    preflight._reset_results()
    with contextlib.redirect_stdout(io.StringIO()):
        rs, sflag, sk2 = preflight._reuse_stable_rows(sess_body, WORK)
run("session-bound-not-reused", rs == 0)
run("session-mismatch-flag-new", sflag is True)

# --- 23. real Phase B path: bad --run-id -> fail + no FS touch, and cleanup no-op ---
run_args_bad = SimpleNamespace(work=WORK, run_id=os.path.join(TMP, "evil"), phase="B")
out = io.StringIO()
with contextlib.redirect_stdout(out):
    ok_b = preflight._phase_b_handoff(run_args_bad)
run("phase-b-invalid-run-id-returns-false", ok_b is False)
run("phase-b-invalid-run-id-prints-fail", "[FAIL]" in out.getvalue())
preflight._cleanup_handoff(run_args_bad.run_id)
run("phase-b-invalid-cleanup-noop", os.path.isfile(sentinel))

# --- 24. cleanup after valid terminal Phase B removes only inside base dir ---
valid_body = json.loads(json.dumps(loaded))
_write_sidecar(valid_body)
_write_sidecar(valid_body)  # idempotent
preflight._cleanup_handoff(valid_body["run_id"])
run("cleanup-after-valid-phase-b",
    not os.path.isfile(preflight._handoff_sidecar_path(valid_body["run_id"])))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
