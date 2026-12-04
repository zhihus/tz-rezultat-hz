# Spec Delta

## Purpose
Уточнить дисциплину вопросов и Юника-фолбэк по итогам живого прогона,
не трогая дословные формулировки §1–§3а, §4–§6.

## ADDED Requirements

### Requirement: Один вызов инструмента вопросов = один раунд
SKILL.md Шаг 2 (Self-Grill) MUST формулировать: один вызов инструмента
= один РАУНД; в вызове допустимо несколько логически связанных вопросов
текущего раунда с собственными полями ответа (Третье правило). Разные
будущие раунды или вопросы, зависящие от ещё не полученных ответов, MUST
отправляться отдельными вызовами. Формулировка «СТРОГО ОДИН вопрос в
вызове» запрещена.

#### Scenario: раунд прожарки
- **WHEN** модель проводит раунд Self-Grill
- **THEN** один вызов AskUserQuestion может содержать несколько вопросов
  одного текущего раунда с отдельными полями; следующая отправка — только
  после получения и обработки всех ответов текущего раунда

### Requirement: Четвёртое правило — про содержание ТЗ
Четвёртое правило MUST формулироваться: ноль вопросов о СОДЕРЖАНИИ ТЗ
после гейта §6; организационные вопросы Шага 3 (образцы, КОД)
разрешены.

#### Scenario: вопрос об образцах после гейта
- **WHEN** после гейта §6 возникает организационный вопрос Шага 3
- **THEN** он разрешён; вопрос о содержании ТЗ — запрещён

### Requirement: Пометки «уточнить по конфигурации» — inline
SKILL.md MUST фиксировать: пометка — inline в тексте ТЗ в месте
неопределённости («[уточнить по конфигурации: …]»); служебный список —
только в финальной сводке и исследование.md, НЕ отдельным блоком в
draft.md.

#### Scenario: служебный блок в draft
- **WHEN** модель кладёт список пометок отдельным блоком в draft.md
- **THEN** это нарушение (F2/F9 линта/гейта)

### Requirement: Target document code is owned by the Step 3 samples pack
The unresolved target document code MUST be requested in the production
Step 3 samples pack, not in the Step 2 §2 content megapack. A code already
present in the canonical project manifest or explicitly provided by the user
MUST be reused. Codes parsed from sample filenames identify reference
samples only; they MUST NOT be adopted as the target document code or imply
that the target TZ is new. `init_project.py` may report that a reference
sample code already exists under the project's `тз/` library, but MUST NOT
emit «НОВОЕ ТЗ» for a code derived from a sample filename. After the target
code is known, Step 3 checks its library path to distinguish an existing TZ
from a genuinely new target; any unresolved new/existing classification is
an organizational Step 3 question. The Step 3 pack also owns the PII mode:
business-ТЗ asks sanitize/keep, technical-ТЗ skips the question and persists
the default `sanitize`. Step 5 MUST reuse saved state.

#### Scenario: target code already known
- **WHEN** the target document code exists in the canonical project manifest
  or an explicit user answer
- **THEN** Step 3 reuses it and does not ask again

#### Scenario: target code unresolved
- **WHEN** the Step 3 samples pack has no target code
- **THEN** the code is asked once in Step 3, not in Step 2, before project
  initialization is finalized and before Step 4 extraction

#### Scenario: sample filename contains a reference code
- **WHEN** init_project parses a code from a sample filename
- **THEN** it treats it only as a reference-sample identifier and never as
  the target document code or evidence of a new target TZ

#### Scenario: business versus technical PII
- **WHEN** the selected doc_type is business-ТЗ or technical-ТЗ
- **THEN** business-ТЗ asks and records sanitize/keep in Step 3; technical-ТЗ
  issues no PII question and records `sanitize` before extraction

### Requirement: Юника-фолбэк в обычном режиме не блокирует Deep Research

После исчерпания лимита async-опросов модель MAY продолжить скан по выгрузке
только в обычном режиме Deep Research, если первоначальная подготовка Unica
уже полностью завершена и её успешный результат подтверждён. Задача Юники
(TTL 1 ч) проверяется `unica_task_result` после другой работы; полученный
результат учитывается, а выгрузка помечается черновой. Это разрешение MUST NOT
применяться к первоначальному обнаружению исходников, первичному
индексированию, контрольному поиску или обязательному начальному
`unica.check`: пока все 11 стадий первоначальной подготовки не завершены,
фолбэк запрещён и агент MUST остановиться с причиной.

#### Scenario: async исчерпан после завершённой первоначальной подготовки

- **WHEN** обычный Deep Research начат после успешного завершения всех 11
  стадий первоначальной подготовки, а последующий вызов Unica ушёл в async
  и лимит опросов исчерпан
- **THEN** модель продолжает работу по выгрузке с пометкой «данные не получены
  через Unica» и позже проверяет исходную задачу по тому же taskId

#### Scenario: async исчерпан во время первоначальной подготовки

- **WHEN** первоначальная подготовка не завершена, а async-опросы для
  обнаружения, индексации, контрольного поиска или начального `unica.check`
  исчерпали лимит
- **THEN** агент блокирует процесс и сообщает причину; скан по выгрузке
  вместо обязательного шага не выполняется

### Requirement: Триггер вопроса про реквизит
SKILL.md Шаг 2 п.3 MUST ограничивать вопрос про реквизит: только для
НОВОГО реквизита, чьего типа нет ни в выгрузке, ни в описании.

#### Scenario: реквизит обоснован сканом
- **WHEN** тип реквизита есть в выгрузке/описании
- **THEN** вопрос не задаётся
