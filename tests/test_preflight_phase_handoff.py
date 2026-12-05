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
import shutil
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


# --- W08: read-only sample verification; no preparation mutation ---
sample_work = os.path.join(TMP, "readonly-samples")
refs = os.path.join(sample_work, "references")
os.makedirs(refs, exist_ok=True)
sample = os.path.join(refs, "Приложение к ТЗ DEMO_V1.docx")
with open(sample, "wb") as f:
    f.write(b"sample")
before = sorted(os.listdir(refs))
with contextlib.redirect_stdout(io.StringIO()):
    readonly_lines = preflight.check_samples_layout(sample_work, read_only=True)
run("phase-b-sample-layout-readonly-fails-on-pending-move",
    any("[FAIL]" in line and "только на чтение" in line for line in readonly_lines))
run("phase-b-sample-layout-readonly-no-mutation",
    sorted(os.listdir(refs)) == before
    and not os.path.exists(os.path.join(refs, "tech"))
    and not os.path.exists(os.path.join(refs, "business")))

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


# --- 25. real content change between fingerprint computation and reuse ---
settings_path = os.path.join(WORK, "settings.yaml")
original_settings = "# settings v1\nalpha: 12345678901234567890\nbeta: 01234567890123456789\n"
with open(settings_path, "w", encoding="utf-8") as f:
    f.write(original_settings)
fp1 = preflight._check_input_fingerprint(
    {"name": "settings", "status": preflight._OK, "required": False}, WORK)
changed_same_size = original_settings.replace("alpha", "omega", 1)
with open(settings_path, "w", encoding="utf-8") as f:
    f.write(changed_same_size)
run("settings-same-size-content-change", len(changed_same_size) == len(original_settings))
fp2 = preflight._check_input_fingerprint(
    {"name": "settings", "status": preflight._OK, "required": False}, WORK)
run("settings-same-size-fingerprint-changes", fp1 != fp2)
longer = original_settings + "gamma: extra-row-200000\n"
with open(settings_path, "w", encoding="utf-8") as f:
    f.write(longer)
fp3 = preflight._check_input_fingerprint(
    {"name": "settings", "status": preflight._OK, "required": False}, WORK)
run("settings-longer-content-changes-fingerprint", fp3 != fp2)
with open(settings_path, "w", encoding="utf-8") as f:
    f.write(original_settings)
fp0 = preflight._check_input_fingerprint(
    {"name": "settings", "status": preflight._OK, "required": False}, WORK)
run("settings-restore-identical-fingerprint", fp0 == fp1)
# reuse path: changed real content -> no reuse; unchanged -> reuse
chg5 = json.loads(json.dumps(loaded))
chg5["checks"] = [{"id": "settings", "verdict": preflight._OK,
                   "requiredness": False, "marker": "stable",
                   "input_fingerprint": fp1}]
with open(settings_path, "w", encoding="utf-8") as f:
    f.write(longer)
_write_sidecar(_recompute_checksum(chg5))
preflight._reset_results()
with contextlib.redirect_stdout(io.StringIO()):
    rr, ss, sk5 = preflight._reuse_stable_rows(chg5, WORK)
run("settings-content-change-no-reuse", rr == 0 and sk5 == ["settings"])
with open(settings_path, "w", encoding="utf-8") as f:
    f.write(original_settings)
_write_sidecar(_recompute_checksum(chg5))
preflight._reset_results()
with contextlib.redirect_stdout(io.StringIO()):
    rr, ss, sk5b = preflight._reuse_stable_rows(chg5, WORK)
run("settings-restore-reuses", rr == 1 and not sk5b)

# --- 26. format-agent: real tree composition change (rename, add, same-size edit) ---
fa_dir = os.path.join(WORK, "format-agent-skill")
os.makedirs(fa_dir, exist_ok=True)
with open(os.path.join(fa_dir, "a.md"), "w", encoding="utf-8") as f:
    f.write("aaa")
with open(os.path.join(fa_dir, "b.md"), "w", encoding="utf-8") as f:
    f.write("bbb")
fa_row = {"name": "format-agent", "status": preflight._OK, "required": False}
fa_fp1 = preflight._fingerprint_format_agent(WORK)
with open(os.path.join(fa_dir, "a.md"), "w", encoding="utf-8") as f:
    f.write("zzz")  # same size
fa_fp2 = preflight._fingerprint_format_agent(WORK)
run("fa-same-size-content-change-changes-fingerprint", fa_fp1 != fa_fp2)
with open(os.path.join(fa_dir, "c.md"), "w", encoding="utf-8") as f:
    f.write("ccc")
fa_fp3 = preflight._fingerprint_format_agent(WORK)
run("fa-file-added-changes-fingerprint", fa_fp3 != fa_fp2)
os.rename(os.path.join(fa_dir, "a.md"), os.path.join(fa_dir, "renamed.md"))
fa_fp4 = preflight._fingerprint_format_agent(WORK)
run("fa-file-renamed-changes-fingerprint", fa_fp4 != fa_fp3)
# restore consistent state
os.rename(os.path.join(fa_dir, "renamed.md"), os.path.join(fa_dir, "a.md"))
os.remove(os.path.join(fa_dir, "c.md"))
with open(os.path.join(fa_dir, "a.md"), "w", encoding="utf-8") as f:
    f.write("aaa")
run("fa-restore-identical-fingerprint", preflight._fingerprint_format_agent(WORK) == fa_fp1)

# --- 27. no false reuse when Python/package input is swapped ---
# `_active_python_path()` зависит от bootstrap-манифеста: в изолированном
# тестовом окружении манифест может быть недоступен и fp корректно вернёт
# None. Сами механизмы проверяем на РЕАЛЬНОМ интерпретаторе репозитория.
_PORTABLE_PY = os.path.join(ROOT, "portable", "python", "python.exe")
_have_portable = os.path.isfile(_PORTABLE_PY)
if _have_portable:
    with mock.patch.object(preflight, "_active_python_path", return_value=_PORTABLE_PY):
        real_runtime_fp = preflight._fingerprint_runtime_row()
        run("runtime-fingerprint-shape", isinstance(real_runtime_fp, str) and real_runtime_fp.startswith("runtime:"))
        fake_r = SimpleNamespace(returncode=0, stdout='{"v":"0.0.0","i":"CPython","s":"TestOS","m":"swapped","vi":[0,0,0],"ver":"test"}\n', stderr="")
        with mock.patch.object(preflight.subprocess, "run", return_value=fake_r):
            swapped_fp = preflight._fingerprint_runtime_row()
        run("runtime-input-swap-changes-fingerprint", swapped_fp != real_runtime_fp)
        pinned_fp1 = preflight._fingerprint_pinned_row()
        run("pinned-fingerprint-shape", isinstance(pinned_fp1, str) and pinned_fp1.startswith("pinned:"))
        fake_info = {
            p: {"version": "9.9.9", "module": preflight._PINNED_IMPORT.get(p.lower(), p.lower()),
                "files": [["mutated/file.py", 123, "deadbeef"]]}
            for p in preflight._pinned_default_for()
        }
        fake_pkg = SimpleNamespace(returncode=0, stdout=json.dumps(fake_info) + "\n", stderr="")
        with mock.patch.object(preflight.subprocess, "run", return_value=fake_pkg):
            swapped_pinned_fp = preflight._fingerprint_pinned_row()
        run("pinned-version-swap-changes-fingerprint", swapped_pinned_fp != pinned_fp1)
else:
    run("runtime-fingerprint-shape", False)
    run("runtime-input-swap-changes-fingerprint", False)
    run("pinned-fingerprint-shape", False)
    run("pinned-version-swap-changes-fingerprint", False)
with mock.patch.object(preflight, "_active_python_path", return_value="no/such/interpreter"):
    run("runtime-missing-interpreter-no-fingerprint", preflight._fingerprint_runtime_row() is None)
    run("pinned-missing-interpreter-no-fingerprint", preflight._fingerprint_pinned_row() is None)

# --- 28. revalidation requires a newly registered result from the actual checker ---
with mock.patch.object(preflight, "_check_unica_session",
                       side_effect=lambda *a, **k: [preflight._line(
                           preflight._OK, "Unica session", "fresh")]) as mock_sess:
    run("revalidate-unica-session",
        preflight._revalidate_row({"id": "Unica session"}, WORK) is True
        and mock_sess.called)
with mock.patch.object(preflight, "_unica_plugin_root",
                       return_value=("fake-root", {"active": {}})), \
     mock.patch.object(preflight, "_unica_target", return_value="fake-target"), \
     mock.patch.object(preflight, "_check_unica_handshake",
                       side_effect=lambda *a, **k: [preflight._line(
                           preflight._OK, "Unica handshake", "fresh")]) as mock_hs:
    run("revalidate-unica-handshake",
        preflight._revalidate_row({"id": "Unica handshake"}, WORK) is True
        and mock_hs.called)
with mock.patch.object(preflight, "check_settings", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "settings", "fresh")]) as mock_st:
    run("revalidate-settings",
        preflight._revalidate_row({"id": "settings"}, WORK) is True
        and mock_st.called)
with mock.patch.object(preflight, "_check_unica_v8project", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "Unica v8project", "fresh")]) as mock_v8:
    run("revalidate-unica-v8project",
        preflight._revalidate_row({"id": "Unica v8project"}, WORK) is True
        and mock_v8.called)
with mock.patch.object(preflight, "_grilling_runtime_check", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "grilling", "fresh")]) as mock_gr:
    run("revalidate-grilling",
        preflight._revalidate_row({"id": "grilling"}, WORK) is True
        and mock_gr.called)
with mock.patch.object(preflight, "check_word_com", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "Word COM", "fresh")]) as mock_wc:
    run("revalidate-word-com",
        preflight._revalidate_row({"id": "word com"}, WORK) is True
        and mock_wc.called)
with mock.patch.object(preflight, "check_libreoffice", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "libreoffice", "fresh")]) as mock_lo:
    run("revalidate-libreoffice",
        preflight._revalidate_row({"id": "libreoffice"}, WORK) is True
        and mock_lo.called)
with mock.patch.object(preflight, "check_powershell", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "powershell", "fresh")]) as mock_ps:
    run("revalidate-powershell",
        preflight._revalidate_row({"id": "powershell"}, WORK) is True
        and mock_ps.called)
with mock.patch.object(preflight, "check_wscript", side_effect=lambda *a, **k: [
        preflight._line(preflight._OK, "wscript", "fresh")]) as mock_ws:
    run("revalidate-wscript",
        preflight._revalidate_row({"id": "wscript"}, WORK) is True
        and mock_ws.called)
with mock.patch.object(preflight, "_runtime_python_slice", side_effect=lambda: [
        preflight._line(preflight._OK, "runtime", "fresh")]) as mock_rt:
    run("revalidate-runtime-registers-result",
        preflight._revalidate_row({"id": "runtime"}, WORK) is True
        and mock_rt.called)
with mock.patch.object(preflight, "_pinned_probe_slice", side_effect=lambda **kw: [
        preflight._line(preflight._OK, "pinned packages", "fresh")]) as mock_pin:
    run("revalidate-pinned-registers-result",
        preflight._revalidate_row({"id": "pinned packages",
                                   "hint": "python-docx; PyYAML"}, WORK) is True
        and mock_pin.called)
with mock.patch.object(preflight, "check_settings", return_value=[]):
    run("revalidate-without-new-result-fails",
        preflight._revalidate_row({"id": "settings"}, WORK) is False)
run("revalidate-unknown-returns-false",
    preflight._revalidate_row({"id": "unknown"}, WORK) is False)

# --- 29. changed required fingerprint blocks Phase B when re-check is impossible ---
fail_body = json.loads(json.dumps(loaded))
fail_body["checks"] = [
    {"id": "unregistered-checker", "verdict": preflight._OK, "requiredness": True,
     "marker": "stable", "input_fingerprint": "garbage-fingerprint"},
]
_write_sidecar(_recompute_checksum(fail_body))
preflight._reset_results()
run_args_fail = SimpleNamespace(work=WORK, run_id=fail_body["run_id"], phase="B")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    ok_fail = preflight._phase_b_handoff(run_args_fail)
run("phase-b-changed-required-fingerprint-blocks", ok_fail is False)
run("phase-b-changed-required-fingerprint-incomplete",
    any(r["name"] == "unregistered-checker" and r["status"] == preflight._INCOMPLETE
        for r in preflight._RESULTS))

# --- 30. successful revalidation registers actual result (settings) ---
reval_body = json.loads(json.dumps(loaded))
reval_body["checks"] = [
    {"id": "settings", "verdict": preflight._OK, "requiredness": False,
     "marker": "revalidate", "input_fingerprint": "garbage"},
]
_write_sidecar(_recompute_checksum(reval_body))
preflight._reset_results()
def _fake_settings(work):
    return preflight._line(preflight._OK, "settings", "перепроверено (фейк)")
with mock.patch.object(preflight, "check_settings", side_effect=_fake_settings):
    run_args_ok = SimpleNamespace(work=WORK, run_id=reval_body["run_id"], phase="B")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok_reval = preflight._phase_b_handoff(run_args_ok)
run("phase-b-successful-revalidation-returns-true", ok_reval is True)
run("phase-b-successful-revalidation-registers-actual",
    any(r["name"] == "settings" and r["status"] == preflight._OK
        for r in preflight._RESULTS))

# --- 31. symlink between run dirs: cleanup first, second untouched ---
base_dir = os.path.join(tempfile.gettempdir(), "tz-rezultat-hz", "preflight")
os.makedirs(base_dir, exist_ok=True)
A = "a" * 32
B = "b" * 32
dirA = os.path.join(base_dir, A)
dirB = os.path.join(base_dir, B)
if os.path.lexists(dirA):
    try:
        if os.path.islink(dirA):
            os.unlink(dirA)
        elif os.path.isdir(dirA):
            shutil.rmtree(dirA)
    except Exception:
        pass
os.makedirs(dirB, exist_ok=True)
sidecar_b = os.path.join(dirB, "phase-a.json")
with open(sidecar_b, "w", encoding="utf-8") as f:
    f.write("keep-me")
with contextlib.suppress(OSError):
    if os.path.lexists(dirA):
        os.unlink(dirA)
os.symlink(dirB, dirA, target_is_directory=True)
preflight._cleanup_handoff(A)
try:
    _sb_content = open(sidecar_b, encoding="utf-8").read()
except Exception:
    _sb_content = None
run("cleanup-symlinked-run-dir-spares-target",
    os.path.isfile(sidecar_b)
    and os.path.isdir(dirB)
    and _sb_content == "keep-me")
try:
    os.unlink(dirA)
except OSError:
    pass

# --- 32. warmup row is informational: excluded from payload even when registered ---
preflight._reset_results()
preflight._register(preflight._OK, "Unica warmup", required=False)
preflight._register(preflight._OK, "settings", required=False)
body_w, _c, _e = preflight._build_handoff_body(SimpleNamespace(work=WORK))
ids_w = [c.get("id") for c in body_w["checks"]]
run("warmup-excluded-from-payload", "Unica warmup" not in ids_w and "settings" in ids_w)
marker_settings = next((c.get("marker") for c in body_w["checks"] if c.get("id") == "settings"), None)
run("settings-marker-stable", marker_settings == "stable")

# --- 33. real Unica dependency dispatch preserves duplicate check rows ---
preflight._reset_results()
plugin_cache = os.path.join(TMP, "unica-cache")
plugin_root = os.path.join(plugin_cache, "9.9.9")
plugin_target = preflight._unica_target()
boot_dir = os.path.join(plugin_root, "bootstrap", "bin", plugin_target)
os.makedirs(boot_dir, exist_ok=True)
with open(os.path.join(plugin_root, ".mcp.json"), "w", encoding="utf-8") as f:
    f.write("{}")
plugin_manifest = {"pluginVersion": "9.9.9", "artifacts": {}}
with open(os.path.join(plugin_root, "runtime-manifest.json"), "w", encoding="utf-8") as f:
    json.dump(plugin_manifest, f)
boot_name = "unica-bootstrap.exe" if plugin_target == "win-x64" else "unica-bootstrap"
with open(os.path.join(boot_dir, boot_name), "wb") as f:
    f.write(b"bootstrap-test")
def _fresh_session(*a, **k):
    return [preflight._line(preflight._OK, "Unica session", "fresh session")]
def _fresh_handshake(*a, **k):
    return [preflight._line(preflight._OK, "Unica handshake", "fresh handshake")]
ready_rows = [("unica", "unica MCP plugin", True, True, [], "A")]
template_rows = [("unica", {"name": "unica MCP plugin", "required": True,
                            "platforms": [], "phase": "A"})]
with mock.patch.object(preflight, "_load_ready_file", return_value=(ready_rows, None)), \
     mock.patch.object(preflight, "_load_dep_template_full",
                       return_value=("fake-template", template_rows)), \
     mock.patch.object(preflight, "_check_unica_plugin_link", return_value=([], True)), \
     mock.patch.object(preflight, "_unica_plugin_root",
                       return_value=(plugin_root, plugin_manifest)), \
     mock.patch.object(preflight, "_check_unica_session", side_effect=_fresh_session), \
     mock.patch.object(preflight, "_check_unica_handshake", side_effect=_fresh_handshake):
    with contextlib.redirect_stdout(io.StringIO()):
        preflight.check_deps(WORK, dispatch=preflight._deps_dispatch,
                             _ctx={"runtime_py": None}, phase="A")
    unica_body, _, _ = preflight._build_handoff_body(ARGS)
    plugin_rows = [r for r in unica_body["checks"]
                   if r.get("check_name") == "Unica plugin"]
    plugin_ids = [r["id"] for r in plugin_rows]
    run("unica-plugin-duplicate-results-preserved",
        len(plugin_rows) == 3 and len(set(plugin_ids)) == 3)
    run("unica-all-handoff-ids-unique",
        len({r["id"] for r in unica_body["checks"]}) == len(unica_body["checks"]))
    run("required-dependency-requiredness-preserved",
        all(r["requiredness"] for r in unica_body["checks"]))
    write_ok, _ = preflight._write_handoff(unica_body)
    run("unica-duplicate-handoff-written", write_ok)
    run("unica-duplicate-handoff-validates",
        preflight._validate_handoff(unica_body["run_id"], WORK)[0] == "ok")
    preflight._reset_results()
    with mock.patch.object(preflight, "_unica_plugin_root",
                           return_value=(plugin_root, plugin_manifest)), \
         mock.patch.object(preflight, "_check_unica_session",
                           side_effect=_fresh_session), \
         mock.patch.object(preflight, "_check_unica_handshake",
                           side_effect=_fresh_handshake):
        with contextlib.redirect_stdout(io.StringIO()):
            phase_b_ok = preflight._phase_b_handoff(SimpleNamespace(
                work=WORK, run_id=unica_body["run_id"], phase="B"))
    run("unica-duplicate-handoff-phase-b-consumed", phase_b_ok is True)
    run("unica-plugin-rows-reused-separately",
        sum(1 for r in preflight._RESULTS
            if r.get("name") == "Unica plugin" and r.get("status") == preflight._OK) == 3)
    run("revalidated-session-requiredness-preserved",
        any(r.get("name") == "Unica session" and r["required"] for r in preflight._RESULTS))
    preflight._cleanup_handoff(unica_body["run_id"])

# --- 34. repeated Unica runtime rows revalidate through one grouped checker ---
repeat_body, _, _ = preflight._build_handoff_body(ARGS)
repeat_body["checks"] = [
    {"id": "Unica runtime#1", "check_name": "Unica runtime",
     "verdict": preflight._OK, "requiredness": True,
     "marker": "revalidate", "input_fingerprint": ""},
    {"id": "Unica runtime#2", "check_name": "Unica runtime",
     "verdict": preflight._OK, "requiredness": True,
     "marker": "revalidate", "input_fingerprint": ""},
]
_write_sidecar(_recompute_checksum(repeat_body))
preflight._reset_results()
def _fresh_runtime(*a, **k):
    preflight._line(preflight._OK, "Unica runtime", "artifact one", required=False)
    preflight._line(preflight._OK, "Unica runtime", "artifact two", required=False)
with mock.patch.object(preflight, "_check_unica_runtime_row", side_effect=_fresh_runtime) as mock_runtime:
    with contextlib.redirect_stdout(io.StringIO()):
        repeat_ok = preflight._phase_b_handoff(SimpleNamespace(
            work=WORK, run_id=repeat_body["run_id"], phase="B"))
run("runtime-repeat-phase-b-revalidated",
    repeat_ok is True and mock_runtime.call_count == 1)
run("runtime-repeat-fresh-results-required",
    all(r["required"] for r in preflight._RESULTS
        if r["name"] == "Unica runtime"))
preflight._cleanup_handoff(repeat_body["run_id"])

# --- 35. tree fingerprint fails closed on walk errors and symlinks ---
tree_root = os.path.join(TMP, "tree-errors")
os.makedirs(os.path.join(tree_root, "sub"), exist_ok=True)
with open(os.path.join(tree_root, "sub", "data.txt"), "w", encoding="utf-8") as f:
    f.write("data")
def _broken_walk(path, *a, **kw):
    kw["onerror"](PermissionError("unreadable child"))
    yield path, [], []
with mock.patch.object(preflight.os, "walk", side_effect=_broken_walk):
    run("tree-walk-error-no-partial-fingerprint",
        preflight._tree_fingerprint(tree_root) is None)
import stat
real_lstat = os.lstat
def _symlink_lstat(path):
    if os.path.basename(path) == "data.txt":
        return SimpleNamespace(st_mode=stat.S_IFLNK)
    return real_lstat(path)
with mock.patch.object(preflight.os, "lstat", side_effect=_symlink_lstat):
    run("tree-symlink-file-fails-closed",
        preflight._tree_fingerprint(tree_root) is None)

# --- 36. file read errors are not represented as missing files ---
missing_fp = preflight._fingerprint_file_bytes(os.path.join(TMP, "not-present"))
run("file-true-absence-distinguished", missing_fp == "file:missing")
with mock.patch.object(preflight, "_sha256_file",
                       side_effect=PermissionError("denied")):
    run("file-read-error-is-unknown",
        preflight._fingerprint_file_bytes(os.path.join(TMP, "some-file")) is None)

# --- 37. Word COM uses real revalidation instead of a weak presence bit ---
with mock.patch.object(preflight, "_target", return_value="win-x64"):
    run("word-com-fingerprint-revalidate",
        preflight._fingerprint_word_com() is None)

# --- 38. timestamp format is strict RFC3339 UTC ---
bad_stamp = json.loads(json.dumps(loaded))
bad_stamp["created_at_utc"] = bad_stamp["created_at_utc"].rstrip("Z")
_write_sidecar(_recompute_checksum(bad_stamp))
run("timestamp-missing-z-is-malformed",
    preflight._validate_handoff(bad_stamp["run_id"], WORK)[0] == "malformed")
bad_stamp = json.loads(json.dumps(loaded))
bad_stamp["expires_at_utc"] = bad_stamp["expires_at_utc"].replace("Z", "+00:00")
_write_sidecar(_recompute_checksum(bad_stamp))
run("timestamp-offset-is-malformed",
    preflight._validate_handoff(bad_stamp["run_id"], WORK)[0] == "malformed")

# --- 39. handoff checksum fields must be SHA-256 hex64 ---
bad_hash = json.loads(json.dumps(loaded))
bad_hash["deps_sha256"] = "not-a-hash"
_write_sidecar(_recompute_checksum(bad_hash))
run("handoff-digest-format-validated",
    preflight._validate_handoff(bad_hash["run_id"], WORK)[0] == "malformed")

# --- 40. unknown file fingerprint propagates through all file-backed rows ---
with mock.patch.object(preflight, "_fingerprint_file_bytes", return_value=None):
    run("settings-read-error-is-unknown", preflight._fingerprint_settings(WORK) is None)
    run("v8project-read-error-is-unknown", preflight._fingerprint_v8project(WORK) is None)
    run("unica-link-read-error-is-unknown", preflight._fingerprint_unica_link() is None)
    run("skill-read-error-is-unknown",
        preflight._fingerprint_skills_row("self-skill", WORK) is None)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
