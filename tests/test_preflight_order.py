# -*- coding: utf-8 -*-
"""Тесты W07–W08 и preflight-unica: выбор проекта, read-only Phase B,
порядок запуска Unica и same-run handoff.

Exit 3 find_config — WARN + пауза до явного выбора, без Unica и без
проектных проверок/мутаций. Явный config/project selection передаётся
через --config-path/--project-name. Phase B остаётся read-only и требует
same-run --run-id. Warm-up выполняется первым live unica.search в сессии.
Недоступность прямого HTTPS при рабочем прокси — WARN «не блокер».
"""
import os
import subprocess
import sys
import tempfile
import unittest
import io
import sys
from contextlib import redirect_stdout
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
    def test_exit3_warn_pauses_before_unica(self):
        work = _mkwork()
        for name in ("a", "b"):
            cf = os.path.join(work, name, "cf")
            os.makedirs(cf, exist_ok=True)
            with open(os.path.join(cf, "Configuration.xml"), "w",
                      encoding="utf-8") as stream:
                stream.write("<Configuration/>")
        r = subprocess.run([PY, "-I", PF, "--work", work, "--harness", "zcode"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        self.assertEqual(r.returncode, 2, out[-700:])
        self.assertIn("[WARN] find_config", out)
        self.assertNotIn("[FAIL] find_config", out)
        self.assertIn("Подготовка проекта приостановлена", out)
        self.assertIn("--config-path", out)
        self.assertNotIn("Unica", out, "preflight продолжил проверки после exit 3")
        self.assertNotIn("перезапуск", out.lower())
        self.assertEqual(out.count("[USER_MESSAGE]"), 1)

    def test_preflight_forwards_explicit_association_selection(self):
        import preflight

        work = _mkwork()
        config_path = os.path.join(work, "selected-config")
        os.makedirs(config_path, exist_ok=True)
        child_result = SimpleNamespace(returncode=0, stdout="", stderr="")
        captured = io.StringIO()
        saved_argv = sys.argv[:]
        try:
            with mock.patch.object(preflight, "check_write", return_value=True), \\
                 mock.patch.object(preflight, "check_harness"), \\
                 mock.patch.object(preflight, "check_deps"), \\
                 mock.patch.object(preflight, "_check_renderer_verdict"), \\
                 mock.patch.object(preflight, "check_settings"), \\
                 mock.patch.object(preflight, "check_format_agent"), \\
                 mock.patch.object(preflight, "check_projects"), \\
                 mock.patch.object(preflight, "check_samples_layout"), \\
                 mock.patch.object(preflight, "_ensure_skill_path"), \\
                 mock.patch.object(preflight.subprocess, "run",
                                    return_value=child_result) as child_run:
                sys.argv = [PF, "--work", work, "--harness", "zcode",
                            "--config-path", config_path,
                            "--project-name", "Проект Б"]
                with redirect_stdout(captured):
                    try:
                        preflight.main()
                    except SystemExit as exc:
                        exit_code = exc.code
            self.assertEqual(exit_code, 0, captured.getvalue()[-500:])
        finally:
            sys.argv = saved_argv

        command = child_run.call_args.args[0]
        self.assertIn("--path", command)
        self.assertEqual(command[command.index("--path") + 1], config_path)
        self.assertIn("--work", command)
        self.assertEqual(command[command.index("--work") + 1], work)
        self.assertIn("--name", command)
        self.assertEqual(command[command.index("--name") + 1], "Проект Б")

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
