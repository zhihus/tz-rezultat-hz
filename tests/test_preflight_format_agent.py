# -*- coding: utf-8 -*-
"""Preflight format-agent contract: runtime verify, explicit prepare, final verify."""

import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(
    HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts"))
SKILL = os.path.abspath(os.path.join(HERE, "..", ".zcode", "skills",
                                     "tz-rezultat-hz"))
sys.path.insert(0, SKILL)
sys.path.insert(0, SCRIPTS)

import bootstrap  # noqa: E402
import preflight  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, condition):
    results.append((name, bool(condition)))
    print("[{}] {}".format("PASS" if condition else "FAIL", name))


def _mk_runtime(root, with_src=True, version="vfa-test"):
    os.makedirs(root, exist_ok=True)
    if with_src:
        source = os.path.join(root, version, "format-agent")
        for rel in bootstrap.FA_FILES:
            path = os.path.join(source, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as stream:
                stream.write(("valid:" + rel).encode("utf-8"))
    with open(os.path.join(root, "manifest.json"), "w", encoding="utf-8") as stream:
        json.dump({"active": {"python": version}}, stream)
    return root


def _verify_synthetic(src_dir, files=None, pin=None, ignore_pycache=False):
    files = bootstrap.FA_FILES if files is None else files
    problems = []
    for rel in files:
        path = os.path.join(src_dir, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            problems.append(rel + " missing")
            continue
        with open(path, "rb") as stream:
            if stream.read().startswith(b"# corrupted by user"):
                problems.append(rel + " corrupted")
    return not problems, "; ".join(problems)


def _check(runtime_root, work, **kwargs):
    original = bootstrap._resolve_root
    bootstrap._resolve_root = lambda *a, **k: runtime_root
    preflight._reset_results()
    output = io.StringIO()
    try:
        with mock.patch.object(bootstrap, "verify_format_agent",
                               side_effect=_verify_synthetic):
            with redirect_stdout(output):
                preflight.check_format_agent(work, **kwargs)
    finally:
        bootstrap._resolve_root = original
    return output.getvalue(), list(preflight._blocking_results())


def _work():
    return tempfile.mkdtemp(prefix="format-agent-work-")


# Explicit preparation is exposed as a distinct CLI action.
work_cli = _work()
original_argv = sys.argv[:]
preflight._reset_results()
try:
    from contextlib import ExitStack
    with ExitStack() as stack:
        write_check = stack.enter_context(mock.patch.object(
            preflight, "check_write", return_value=True))
        format_check = stack.enter_context(mock.patch.object(
            preflight, "check_format_agent"))
        stack.enter_context(mock.patch.object(sys, "argv", [
            "preflight.py", "--work", work_cli, "--prepare-format-agent"]))
        with redirect_stdout(io.StringIO()):
            try:
                preflight.main()
            except SystemExit as exc:
                cli_exit = exc.code
    write_check.assert_called_once_with(work_cli)
    format_check.assert_called_once_with(work_cli, prepare=True)
    run("explicit-prepare-cli", cli_exit == 0)
finally:
    sys.argv = original_argv

# Existing valid work copy is checked and left untouched.
runtime = _mk_runtime(tempfile.mkdtemp(prefix="format-agent-runtime-"))
work = _work()
src = os.path.join(runtime, "vfa-test", "format-agent")
dst = os.path.join(work, "format-agent-skill")
shutil.copytree(src, dst)
out, blocking = _check(runtime, work, require_work_copy=True)
run("existing-copy-valid", "[OK  ]" in out and not blocking)

# A corrupt existing copy is never overwritten by check or prepare.
work_bad = _work()
dst_bad = os.path.join(work_bad, "format-agent-skill")
shutil.copytree(src, dst_bad)
target = os.path.join(dst_bad, "main.py")
with open(target, "wb") as stream:
    stream.write(b"# corrupted by user\n")
out, blocking = _check(runtime, work_bad, prepare=True)
with open(target, "rb") as stream:
    preserved = stream.read() == b"# corrupted by user\n"
run("corrupt-copy-fails", "[FAIL]" in out and bool(blocking))
run("corrupt-copy-not-overwritten", preserved)

# A missing runtime manifest or source fails closed.
missing_manifest = tempfile.mkdtemp(prefix="format-agent-no-manifest-")
out, blocking = _check(missing_manifest, _work())
run("missing-runtime-manifest-fails", "[FAIL]" in out and bool(blocking))

missing_source = tempfile.mkdtemp(prefix="format-agent-no-source-")
os.makedirs(os.path.join(missing_source, "vfa-test"), exist_ok=True)
with open(os.path.join(missing_source, "manifest.json"), "w", encoding="utf-8") as stream:
    json.dump({"active": {"python": "vfa-test"}}, stream)
out, blocking = _check(missing_source, _work())
run("missing-runtime-source-fails", "[FAIL]" in out and bool(blocking))

# Phase A: validate runtime source only; do not copy into the work folder.
work_a = _work()
out, blocking = _check(runtime, work_a)
run("phase-a-source-verified", "[OK  ]" in out and not blocking)
run("phase-a-does-not-copy", not os.path.exists(
    os.path.join(work_a, "format-agent-skill")))

# Final Phase B rejects a missing work copy, but does not create it.
work_b = _work()
out, blocking = _check(runtime, work_b, require_work_copy=True)
run("final-b-missing-copy-fails", "[FAIL]" in out and bool(blocking))
run("final-b-does-not-copy", not os.path.exists(
    os.path.join(work_b, "format-agent-skill")))

# Explicit preparation installs the verified runtime copy; final read-only check passes.
work_prep = _work()
out, blocking = _check(runtime, work_prep, prepare=True)
installed = os.path.join(work_prep, "format-agent-skill")
run("explicit-prepare-copies", "[ИСПРАВЛЕНО]" in out and not blocking
    and os.path.isdir(installed))
out, blocking = _check(runtime, work_prep, require_work_copy=True)
run("final-check-after-prepare", "[OK  ]" in out and not blocking)

fails = [name for name, passed in results if not passed]
print("ИТОГ: {} ({}/{})".format(
    "FAIL" if fails else "PASS", len(results) - len(fails), len(results)))
sys.exit(1 if fails else 0)
