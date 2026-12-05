# -*- coding: utf-8 -*-
"""Тесты В1–В3 (preflight-unica): порядок find_config → Юника, прогрев
индекса, сеть «не блокер».

В2: без v8project.yaml preflight сначала запускает find_config (v8project
создан → перезапуск) и НЕ делает ни одного вызова Unica (в отчёте нет
строк «Unica») — полный потерянный круг «preflight → unica → перезапуск»
исключён. W02: код 42 больше НЕ прокидывается наружу — preflight
останавливается с «перезапустите» в выводе и кодом 1 (контракт 0/1/2).
В1 (unica-live-session-warmup §3): при живом v8project.yaml check_unica НЕ
прогревает индекс отдельным процессом — прогрев первым живым вызовом в
активной сессии (оркестрация скилла); в отчёте информационная строка.
В3: недоступность прямого HTTPS при рабочем прокси — WARN «не блокер»,
не FAIL (handshake через прокси достаточен).
"""
import os
import subprocess
import sys
import tempfile
import unittest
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
    def test_v2_findconfig_before_unica(self):
        work = _mkwork()
        cf = os.path.join(work, "cf")
        os.makedirs(cf, exist_ok=True)
        open(os.path.join(cf, "Configuration.xml"), "w", encoding="utf-8").write("<Configuration/>")
        r = subprocess.run([PY, "-I", PF, "--work", work, "--harness", "zcode"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        # W02: код 42 удалён из контракта preflight — перезапуск означает 1
        self.assertEqual(r.returncode, 1, out[-500:])
        self.assertNotEqual(r.returncode, 42, "preflight протащил код 42")
        self.assertIn("перезапус", out.lower())
        self.assertEqual(out.count("[USER_MESSAGE]"), 1,
                         "find_config restart message must not trigger a duplicate generic message")
        self.assertNotIn("Unica", out, "preflight тронул Unica до find_config")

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
