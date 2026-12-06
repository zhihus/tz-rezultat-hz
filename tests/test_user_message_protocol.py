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

    def test_preflight_does_not_spawn_find_config(self):
        work = os.getcwd()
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
            patched["check_write"].return_value = True
            patched["_emit_handoff"].return_value = (True, "")
            preflight._main_body(args)
        child_run.assert_not_called()

    def test_find_config_exit3_emits_pause_not_restart(self):
        output = self.capture(find_config._pause_for_association)
        self.assertEqual(output.count("[USER_MESSAGE]"), 1)
        self.assertIn("[WARN] ассоциация конфигурации и проекта не определена", output)
        self.assertIn("Подготовка проекта приостановлена", output)
        self.assertIn("Работа остановлена.", output)
        self.assertNotIn("перезапуст", output.lower())
        self.assertTrue(user_messages.has_emitted_blocking_user_message())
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
