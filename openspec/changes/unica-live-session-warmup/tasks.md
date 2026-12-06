# Tasks

TEST FIRST: красный тест → фикс → зелёный; зеркала + sync_check на каждый
коммит.

## 1. Preflight: регистрация MCP-сервера (mcp.servers.unica)

- [x] 1.1 Красный тест `tests/test_unica_mcp_config.py`: плагин включён, но
  `mcp.servers.unica` отсутствует → FAIL; command → несуществующий файл →
  FAIL; версия command ≠ кэш → FAIL; валидная регистрация → OK.
- [x] 1.2 Зелёный: `_check_unica_plugin_link` проверяет `mcp.servers.unica`
  (присутствие, command-файл, версия); FAIL = блокер.

## 2. Preflight: живая MCP-сессия (лог клиента)

- [x] 2.1 Красный тест `tests/test_unica_session_check.py`: connected в
  активной сессии + workspaceKey → OK; connected в другой сессии → FAIL;
  connected + closed после → FAIL; событий нет → FAIL; нет
  `ZCODE_SESSION_ID` → WARN (не блокер).
- [x] 2.2 Зелёный: `_check_unica_session(work)` читает
  `~/.zcode/cli/log/zcode-<дата>.jsonl`, сверяет sessionId/workspaceKey;
  вызов в `_unica_plugin_block` и `check_unica`.
- [x] 2.3 Регрессия (найдена в сквозном тесте): относительный `--work`
  абсолютизируется через `_work_folder_resolved` — тест
  `session-relative-work-ok` в `test_unica_session_check.py`.

## 3. Preflight: убрать ложный прогрев

- [x] 3.1 Красный тест `tests/test_unica_no_false_ready.py`: при живом
  v8project.yaml preflight НЕ запускает bootstrap для прогрева и НЕ
  печатает `[OK] Unica index`; информационная строка о прогреве в сессии
  присутствует. (Обновить `test_preflight_order.py::test_v1_warmup_called_with_v8project`
  на инвертированный сценарий.)
- [x] 3.2 Зелёный: `_check_unica_index` исключён из `_unica_plugin_block`
  и `check_unica`; handshake сохранён (комментарий: не доказательство
  сессии/индекса).

## 4. Вердикт живого вызова (оркестрация)

- [x] 4.1 Красный тест `tests/test_unica_warmup_verdict.py`: `working` →
  не готов; RPC error / isError / invalid_state / пустой → не готов;
  валидный результат → готов; async → task_result готов → готов;
  незавершённая задача (нет валидного результата) → не готов (СТОП).
- [x] 4.2 Зелёный: `_unica_index_verdict` (переиспользуется как вердикт
  живого вызова) + документированное правило прогрева в
  `references/unica-setup.ru.md` (контракт ожидания: native MCP Tasks либо `unica.task.get`/`unica.task.result` ≤ 7000 мс, тот же taskId после разрыва; без фикса 7 с/900 с; СТОП без подтверждённого индекса).

## 5. Документация

- [x] 5.1 SKILL.md: порядок «preflight → первый живой вызов unica.search →
  подтверждение индекса → работа»; убрать «прогрев — первый тяжёлый шаг
  preflight (блокирующий)»; СТОП на таймаут/недоступность.
- [x] 5.2 step-protocol.ru.md: то же (Step 1 exit / Step 2 entry).
- [x] 5.3 unica-setup.ru.md: «Дисциплина вызовов» и «Non-blocking
  fallback» — единое правило прогрева; индекс в RAM живой сессии.
- [x] 5.4 process.md: Step 1 exit — подтверждённый индекс (живой вызов).

## 6. Зеркала и регрессия

- [x] 6.1 Зеркала `конвейер/` + `~/.agents/skills/tz-rezultat-hz/` в том же
  коммите; `sync_check.py` → «чисто».
- [x] 6.2 Полный regression: `portable/python/python.exe tests/run_all.py`.

## 7. Реальный сквозной тест в ZCode

- [x] 7.1 Зафиксировать PID процесса `unica.exe` (живая сессия),
  выполнить первый живой вызов `unica.search`, при `working` — native Tasks либо `unica.task.result` (≤ 7000 мс, тот же taskId); зафиксировать последовательность вызовов и
  результат индексирования; повторный вызов — тот же PID, без
  повторного прогрева.
- [x] 7.2 Повторить preflight после изменений: `[OK] Unica session`,
  нет `[OK] Unica index`.

## 8. Закрытие

- [x] 8.1 OpenSpec validate; коммит(ы) + push в `develop-integration`;
  обновление описания PR №2 (коммиты + результаты проверок).