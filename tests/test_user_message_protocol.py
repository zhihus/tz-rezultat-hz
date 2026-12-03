# -*- coding: utf-8 -*-
import contextlib
import io
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

SCRIPTS = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", ".zcode", "skills",
    "tz-rezultat-hz", "scripts"))
sys.path.insert(0, SCRIPTS)

import find_config
import preflight
import user_messages


class UserMessageProtocolTests(unittest.TestCase):
    def setUp(self):
        user_messages._EMITTED.clear()
        preflight._reset_results()

    def capture(self, fn):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            fn()
        return output.getvalue()

    def test_successful_check_is_silent(self):
        output = self.capture(
            lambda: preflight._line(preflight._OK, "runtime", "runtime ready"))
        self.assertNotIn("[USER_MESSAGE]", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_blocking_failure_emits_message_and_keeps_nonzero_exit(self):
        output = self.capture(
            lambda: preflight._line(preflight._FAIL, "runtime", "runtime missing"))
        self.assertIn("[USER_MESSAGE] Не удалось запустить обработку файлов:", output)
        self.assertEqual(preflight._final_exit_code(), 1)

    def test_recoverable_warning_emits_message_and_keeps_zero_exit(self):
        output = self.capture(
            lambda: preflight._line(preflight._WARN, "grilling",
                                    "optional component is not installed"))
        self.assertIn("[USER_MESSAGE] Инструмент для дополнительной проверки полноты требований", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_only_final_renderer_outcome_is_reported(self):
        preflight._register(preflight._WARN, "word com", required=False)
        preflight._register(preflight._WARN, "libreoffice", required=False)
        output = self.capture(preflight._check_renderer_verdict)
        self.assertIn("[USER_MESSAGE] Не удалось собрать документ:", output)
        self.assertNotIn("Microsoft Word для подготовки", output)
        self.assertNotIn("запасную программу LibreOffice", output)
        self.assertEqual(preflight._final_exit_code(), 1)

    def test_one_working_renderer_reports_only_the_failed_fallback(self):
        preflight._register(preflight._WARN, "word com", required=False)
        preflight._register(preflight._OK, "libreoffice", required=False)
        output = self.capture(preflight._check_renderer_verdict)
        self.assertIn("[USER_MESSAGE] Не удалось использовать Microsoft Word", output)
        self.assertNotIn("Не удалось собрать документ", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_not_applicable_word_does_not_report_word_failure(self):
        preflight._register(preflight._NOT_APPLICABLE, "word com", required=False)
        preflight._register(preflight._OK, "libreoffice", required=False)
        output = self.capture(preflight._check_renderer_verdict)
        self.assertNotIn("[USER_MESSAGE]", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_forwarded_child_blocker_is_not_duplicated(self):
        child = SimpleNamespace(
            stdout="[USER_MESSAGE] Дочернее сообщение",
            stderr="",
            returncode=1)
        with mock.patch("preflight.subprocess.run", return_value=child):
            output = self.capture(lambda: preflight._main_body(
                SimpleNamespace(work=os.getcwd(), harness="zcode")))
        self.assertEqual(output.count("[USER_MESSAGE]"), 1)
        self.assertTrue(preflight._CHILD_BLOCKING_MESSAGE_FORWARDED)
        self.assertFalse(user_messages.has_emitted_blocking_user_message())
        self.assertEqual(preflight._final_exit_code(), 1)

    def test_parent_emits_fallback_when_child_has_no_message(self):
        child = SimpleNamespace(stdout="[FAIL] no details", stderr="", returncode=1)
        with mock.patch("preflight.subprocess.run", return_value=child):
            output = self.capture(lambda: preflight._main_body(
                SimpleNamespace(work=os.getcwd(), harness="zcode")))
        self.assertEqual(output.count("[USER_MESSAGE]"), 1)
        self.assertFalse(preflight._CHILD_BLOCKING_MESSAGE_FORWARDED)
        self.assertTrue(user_messages.has_emitted_blocking_user_message())
        self.assertEqual(preflight._final_exit_code(), 1)

    def test_new_project_without_manifest_is_silent(self):
        output = self.capture(
            lambda: preflight._line(preflight._WARN, "проект",
                                    "манифеста нет — проект появится после разбора образцов (Шаг 3)"))
        self.assertNotIn("[USER_MESSAGE]", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_informational_harness_warning_is_silent(self):
        output = self.capture(
            lambda: preflight._line(preflight._WARN, "харнесс",
                                    "ZCode session tools are checked by the agent"))
        self.assertNotIn("[USER_MESSAGE]", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_optional_skip_is_silent_and_does_not_block(self):
        output = self.capture(
            lambda: preflight._line(preflight._SKIP, "deps",
                                    "optional entry disabled", required=False))
        self.assertNotIn("[USER_MESSAGE]", output)
        self.assertEqual(preflight._final_exit_code(), 0)

    def test_nonblocking_warning_is_not_a_blocking_notice(self):
        self.capture(lambda: user_messages.emit_user_message("grilling_optional"))
        self.assertFalse(user_messages.has_emitted_blocking_user_message())

    def test_restart_is_emitted_once_as_ready_user_message(self):
        output = self.capture(lambda: find_config._print_restart("zcode"))
        self.assertEqual(output.count("[USER_MESSAGE]"), 1)
        self.assertIn("Текущая сессия ZCode", output)
        self.assertIn("Работа остановлена до перезапуска сессии.", output)
        self.assertNotIn("Чтобы продолжить составление ТЗ", output)

    def test_unica_session_failure_is_not_mislabeled_as_new_config_restart(self):
        key = preflight._user_message_for(
            preflight._FAIL, "Unica session", "сервер не подключён")
        self.assertEqual(key, "unica_session_missing")
        self.assertNotEqual(key, "unica_restart_required")

    def test_message_registry_is_single_line_and_formattable(self):
        for key, template in user_messages._MESSAGES.items():
            with self.subTest(key=key):
                self.assertNotIn("\n", template)
                self.assertNotIn("\r", template)
                values = {"name": "component", "harness": "ZCode"}
                rendered = template.format(**values)
                self.assertTrue(rendered)
                self.assertNotIn("\n", rendered)
                self.assertNotIn("\r", rendered)

    def test_same_message_is_emitted_once(self):
        output = self.capture(lambda: (
            user_messages.emit_user_message("python_runtime"),
            user_messages.emit_user_message("python_runtime")))
        self.assertEqual(output.count("[USER_MESSAGE]"), 1)


if __name__ == "__main__":
    unittest.main()
