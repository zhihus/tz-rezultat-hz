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
        with mock.patch.multiple(
            preflight,
            check_write=mock.DEFAULT,
            check_harness=mock.DEFAULT,
            check_deps=mock.DEFAULT,
            _check_renderer_verdict=mock.DEFAULT,
            check_settings=mock.DEFAULT,
            check_format_agent=mock.DEFAULT,
            _emit_handoff=mock.DEFAULT,
        ) as patched, mock.patch.object(preflight.subprocess, "run") as child_run:
            preflight.check_write.return_value = True
            preflight._emit_handoff.return_value = (True, "")
            preflight._reset_results()
            preflight._main_body(args)
        child_run.assert_not_called()
        patched["check_format_agent"].assert_called_once_with(
            work, require_work_copy=False)

    def test_final_phase_b_does_not_invoke_find_config(self):
        import preflight

        work = _mkwork()
        project = os.path.join(work, "projects", "demo")
        os.makedirs(project, exist_ok=True)
        args = SimpleNamespace(work=work, harness="zcode",
                               phase="B", run_id="a" * 32)
        import check_layout
        with mock.patch.object(check_layout, "check_project", return_value=True) as layout_check, \
             mock.patch.multiple(
            preflight,
            check_write=mock.DEFAULT,
            _phase_b_handoff=mock.DEFAULT,
            check_deps=mock.DEFAULT,
            check_projects=mock.DEFAULT,
            check_samples_layout=mock.DEFAULT,
            check_format_agent=mock.DEFAULT,
            _ensure_skill_path=mock.DEFAULT,
        ) as patched, mock.patch.object(preflight.subprocess, "run") as child_run:
            preflight.check_write.return_value = True
            preflight._phase_b_handoff.return_value = True
            preflight._reset_results()
            preflight._main_body(args)
        child_run.assert_not_called()
        patched["check_samples_layout"].assert_called_once_with(
            work, read_only=True)
        patched["check_format_agent"].assert_called_once_with(
            work, require_work_copy=True)
        layout_check.assert_called_once_with(project, work, read_only=True)

    def test_phase_all_uses_read_only_layout_checks(self):
        import preflight
        import check_layout

        work = _mkwork()
        project = os.path.join(work, "projects", "demo")
        os.makedirs(project, exist_ok=True)
        args = SimpleNamespace(work=work, harness="zcode",
                               phase="all", run_id=None)
        with mock.patch.multiple(
            preflight,
            check_write=mock.DEFAULT,
            check_harness=mock.DEFAULT,
            check_deps=mock.DEFAULT,
            _check_renderer_verdict=mock.DEFAULT,
            check_settings=mock.DEFAULT,
            check_format_agent=mock.DEFAULT,
            check_projects=mock.DEFAULT,
            check_samples_layout=mock.DEFAULT,
            _ensure_skill_path=mock.DEFAULT,
            _emit_handoff=mock.DEFAULT,
        ) as patched, mock.patch.object(
            check_layout, "check_project", return_value=True) as layout_check:
            patched["check_write"].return_value = True
            patched["_emit_handoff"].return_value = (True, "")
            preflight._reset_results()
            preflight._main_body(args)
        patched["check_samples_layout"].assert_called_once_with(
            work, read_only=True)
        patched["check_format_agent"].assert_called_once_with(
            work, require_work_copy=True)
        layout_check.assert_called_once_with(project, work, read_only=True)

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

    def test_phase_a_plugin_row_does_not_check_v8project_or_index(self):
        """unica-live-session-warmup §3: preflight НЕ прогревает индекс
        отдельным процессом даже при живом v8project.yaml; прогрев — первым
        живым вызовом в активной сессии (оркестрация скилла)."""
        import preflight
        work = _mkwork()
        open(os.path.join(work, "v8project.yaml"), "w", encoding="utf-8").write(
            "source-set:\n- name: main\n  path: cf\n")
        plugin_root = tempfile.mkdtemp(prefix="fake-unica-plugin-")
        for item in (".mcp.json", "runtime-manifest.json"):
            open(os.path.join(plugin_root, item), "w", encoding="utf-8").write("{}")
        os.makedirs(os.path.join(plugin_root, "bootstrap"), exist_ok=True)
        boot = os.path.join(plugin_root, "bootstrap", "unica-bootstrap")
        open(boot, "w", encoding="utf-8").write("fake")
        with mock.patch.multiple(
            preflight,
            _check_unica_plugin_link=mock.DEFAULT,
            _unica_plugin_root=mock.DEFAULT,
            _check_unica_v8project=mock.DEFAULT,
            _runtime_cache_slice=mock.DEFAULT,
            _unica_bootstrap=mock.DEFAULT,
            _check_unica_session=mock.DEFAULT,
            _check_unica_index=mock.DEFAULT,
        ):
            preflight._check_unica_plugin_link.return_value = ([], True)
            preflight._unica_plugin_root.return_value = (plugin_root, {"pluginVersion": "1.0.0"})
            preflight._check_unica_v8project.return_value = []
            preflight._runtime_cache_slice.return_value = []
            preflight._unica_bootstrap.return_value = boot
            preflight._check_unica_session.return_value = []
            plugin_row = preflight._check_unica_plugin_row(
                work, plugin_base=plugin_root, do_handshake=False)
            preflight._check_unica_index.assert_not_called()
            preflight._check_unica_v8project.assert_not_called()
            combined = preflight.check_unica(work, do_handshake=False)
            preflight._check_unica_index.assert_not_called()
            preflight._check_unica_v8project.assert_not_called()
        lines = plugin_row + combined
        joined = "\n".join(lines)
        self.assertNotIn("Unica index", joined,
                         "preflight заявляет готовность индекса")
        self.assertIn("первым живым вызовом", joined,
                       "нет информационной строки о прогреве в сессии")

    def test_v8project_dependency_is_dispatched_only_in_phase_b(self):
        import preflight

        work = _mkwork()
        ready = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                             "references", "deps.yaml")
        template = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                                "references", "deps.template.ru.yaml")

        def dispatch(name, dispatch_work, ctx):
            if name == "v8project.yaml (work folder)":
                return preflight._deps_dispatch(name, dispatch_work, ctx)
            return []

        with mock.patch.object(
            preflight, "_check_unica_v8project",
            return_value=[preflight._line(preflight._OK, "Unica v8project", "test")]) as check:
            preflight._reset_results()
            phase_a = preflight.check_deps(
                work, ready_path=ready, template_path=template,
                dispatch=dispatch, phase="A")
            check.assert_not_called()
            assert any("[DEFERRED]" in line and "v8project" in line for line in phase_a)

            preflight._reset_results()
            phase_b = preflight.check_deps(
                work, ready_path=ready, template_path=template,
                dispatch=dispatch, phase="B")
            check.assert_called_once_with(work)
            assert any("Unica v8project" in line for line in phase_b)

    def test_v3_network_warn_not_fail(self):
        import preflight
        opener = mock.Mock()
        opener.open.side_effect = OSError("proxy TLS blocked")
        from contextlib import ExitStack
        with ExitStack() as stack:
            stack.enter_context(mock.patch.dict(
                os.environ, {"HTTPS_PROXY": "http://127.0.0.1:8080"}))
            stack.enter_context(mock.patch(
                "urllib.request.urlopen", side_effect=OSError("blocked")))
            stack.enter_context(mock.patch(
                "socket.create_connection", return_value=mock.Mock()))
            stack.enter_context(mock.patch(
                "urllib.request.build_opener", return_value=opener))
            proxy, lines = preflight._check_unica_network()
        joined = "\n".join(lines)
        self.assertEqual(proxy, "http://127.0.0.1:8080")
        self.assertNotIn("[FAIL]", joined)
        self.assertIn("[WARN]", joined)
        self.assertIn("не блокер", joined)


if __name__ == "__main__":
    unittest.main()
