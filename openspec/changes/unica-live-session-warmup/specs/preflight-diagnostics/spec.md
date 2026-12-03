# Spec Delta

## Purpose
Preflight не содержит блокирующего прогрева индекса отдельным процессом:
единственный дочерний процесс Unica — handshake-проба bootstrap-бинарника.

## MODIFIED Requirements

### Requirement: Дочерние процессы Unica корректно завершаются
`_check_unica_handshake` MUST использовать `try/finally` вокруг `Popen` и
MUST гарантировать `terminate()` + `wait()` с `kill()`-fallback при любом
исключении, включая `BrokenPipeError` при записи в `stdin`. Завершённые
процессы не остаются завершёнными без `wait()`. Отдельного дочернего
процесса для прогрева индекса в preflight НЕТ: `_check_unica_index`
исключён из отчётного потока (прогрев — первый живой вызов в активной
сессии, оркестрация скилла).

#### Scenario: BrokenPipe при записи в stdin
- **WHEN** дочерний процесс handshake завершается до записи запроса и вызов `stdin.write` бросает `BrokenPipeError`
- **THEN** исключение обрабатывается, процесс завершается (terminate/kill), preflight печатает `[FAIL]` с диагностикой и не завершается необработанным traceback

#### Scenario: таймаут ожидания ответа
- **WHEN** ответ сервера не приходит за таймаут
- **THEN** процесс завершается и preflight печатает `[FAIL]` с последствиями

#### Scenario: прогрев не запускает дочерний процесс
- **WHEN** preflight проходит блок Unica при живом v8project.yaml
- **THEN** `unica-bootstrap.exe` для прогрева индекса НЕ запускается; в
  отчёте нет `[OK] Unica index`