# -*- coding: utf-8 -*-
"""W07–W08: Phase A/Phase B ordering and same-run handoff.

find_config is a separate Phase B preparation action after the first live
unica.view; Preflight never invokes it. Final Phase B is read-only and requires
the same-run --run-id handoff.
"""
import os
import subprocess
import sys
import tempfile
import unittest
import sys
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PF = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "preflight.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
if not os.path.isfile(PY):
    PY = sys.executable
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                               "tz-rezultat-hz", "scripts"))


def _mkwork():
    work = tempfile.mkdtemp(prefix="pf-order-")
    os.makedirs(os.path.join(work, "references"), exist_ok=True)
    return work


class TestOrder(unittest.TestCase):
    def test_phase_a_does_not_invoke_find_config(self):
        import preflight

        work = _mkwork()
        args = SimpleNamespace(work=work, harness="zcode",
                               phase="A", run_id=None)
        with mock.patch.object(preflight, "check_write", return_value=True), \\
             mock.patch.object(preflight, "check_harness"), \\
             mock.patch.object(preflight, "check_deps"), \\
             mock.patch.object(preflight, "_check_renderer_verdict"), \\
             mock.patch.object(preflight, "check_settings"), \\
             mock.patch.object(preflight, "check_format_agent"), \\
             mock.patch.object(preflight, "_emit_handoff",
                                return_value=(True, "")), \\
             mock.patch.object(preflight.subprocess, "run") as child_run:
            preflight._reset_results()
            preflight._main_body(args)
        child_run.assert_not_called()

    def test_final_phase_b_does_not_invoke_find_config(self):
        import preflight

        work = _mkwork()
        args = SimpleNamespace(work=work, harness="zcode",
                               phase="B", run_id="a" * 32)
        with mock.patch.object(preflight, "check_write", return_value=True), \\
             mock.patch.object(preflight, "_phase_b_handoff", return_value=True), \\
             mock.patch.object(preflight, "check_deps"), \\
             mock.patch.object(preflight, "check_projects"), \\
             mock.patch.object(preflight, "check_samples_layout") as samples, \\
             mock.patch.object(preflight, "_ensure_skill_path"), \\
             mock.patch.object(preflight.subprocess, "run") as child_run:
            preflight._reset_results()
            preflight._main_body(args)
        child_run.assert_not_called()
        samples.assert_called_once_with(work, read_only=True)

    def test_phase_b_requires_same_run_handoff(self):
        work = _mkwork()
        r = subprocess.run([PY, "-I", PF, "--work", work, "--harness", "zcode",
                            "--phase", "B"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        self.assertEqual(r.returncode, 1, out[-500:])
        self.assertIn("--run-id", out)
        self.assertFalse(os.path.exists(os.path.join(work, "references", "tech")))
        self.assertFalse(os.path.exists(os.path.join(work, "references", "business")))

    def test_v1_warmup_not_called_with_v8project(self):
        """unica-live-session-warmup §3: preflight НЕ прогревает индекс
        отдельным процессом даже при живом v8project.yaml; прогрев — первым
        живым вызовом в активной сессии (оркестрация скилла)."""
        import preflight
        work = _mkwork()
        open(os.path.join(work, "v8project.yaml"), "w", encoding="utf-8").write(
            "source-set:\n- name: main\n  path: cf\n")
        called = []
        with mock.patch.object(preflight, "_check_unica_index",
                               lambda *a, **k: called.append(a) or []):
            lines = preflight.check_unica(work, do_handshake=False)
        self.assertFalse(called, "preflight прогревает индекс отдельным процессом")
        joined = "\n".join(lines)
        self.assertNotIn("Unica index", joined,
                         "preflight заявляет готовность индекса")
        self.assertIn("первым живым вызовом", joined,
                       "нет информационной строки о прогреве в сессии")

    def test_v3_network_warn_not_fail(self):
        import preflight
        with mock.patch("urllib.request.urlopen",
                        side_effect=OSError("blocked")):
            proxy, lines = preflight._check_unica_network()
        joined = "\n".join(lines)
        self.assertNotIn("[FAIL]", joined)
        self.assertIn("[WARN]", joined)
        self.assertIn("не блокер", joined)


if __name__ == "__main__":
    unittest.main()
