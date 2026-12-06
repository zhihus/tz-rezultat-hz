# Tasks

> The checked entries below record the original implementation. The old
> Step5 samples-pack location in checked task 1.5 is superseded by follow-up
> tasks in section 3 and is not the current normative target.

- [x] 1.1 SKILL.md Step 2: PACKS RULE — вопросы пользователю выдаются ТОЛЬКО
  пакетами в трёх фиксированных точках ДО создания (content pack перед
  гейтом §6 — вопросы журнала подряд, «вопросов больше нет» предшествует
  «Могу ли я начинать?»; samples pack в Шаге 5 перед первой сборкой
  шаблона; map pack — все вопросы из всех нарушений check_map одной
  партией, затем один re-run). По одному вопросу между работой — ЗАПРЕЩЕНО.
  Self-Grill (§2 п.0) — исключение из фиксированного времени question packs;
  один вызов инструмента = один раунд, внутри раунда допустимо несколько
  связанных вопросов с отдельными полями ответа.
- [x] 1.2 SKILL.md Step 2: RESTATE-THE-ANSWER — после каждой отвеченной
  пакета агент ПЕРЕФРАСИРОВАТЬ каждый ответ своими словами на языке
  конфигурации (CLAMBER answer-in-context); не может перефразировать
  конкретно → ответ недостаточен → уточняющий вопрос (Rule 6 — стоп до
  ответа).
- [x] 1.3 SKILL.md Step 2 п.3: MEGAPACK COMPOSITION BY DOC_TYPE — тип
  документа выбирается ПЕРВЫМ в мегапакете; вопрос ПДн (§2 п.2) задаётся
  ТОЛЬКО для бизнес-ТЗ; для технического ТЗ пропускается (вербатим-текст
  пакета НЕ редактируется — enforcement на call-site + contract test).
- [x] 1.4 SKILL.md Step 2: NEW-OBJECT-NAMES EXCEPTION — имена/заголовки
  НОВЫХ интерфейсных объектов (кнопка, команда, роль) — USER-ONLY вопросы
  CONTENT pack, задаются ДО гейта §6 (структура, не контент); никогда не
  выдумываются в Шаге 7.
- [x] 1.5 SKILL.md Step 5: samples pack — пакет перед первой сборкой
  шаблона (выбор образцов, код документа, PII-режим ДО extract_spec,
  scope шаблона).
- [x] 1.6 SKILL.md Step 6: map pack — все вопросы из всех нарушений
  check_map одной партией, затем один re-run.
- [x] 2.1 Красные тесты (TEST FIRST): tests/test_check_questions.py —
  absence-claim «не найдено в конфигурации» без упоминания cfe/caller
  (ОткрытьФорму/обработчики) → [ПРЕДУПРЕЖДЕНИЕ] «ответ поверхностный —
  дожать исследование» в сводке, код 0 (не блокирует); с упоминанием
  cfe/caller → чисто, без предупреждения; ANSWERABLE/ORG — проверка не
  применяется.
- [x] 2.2 scripts/check_questions.py: DEPTH CHECK — для USER-ONLY/DIVERGENT
  вопроса с absence-claim в ответе: упоминание расширения (cfe) ИЛИ
  caller-based поиска (ОткрытьФорму/обработчики) → чисто; без упоминания →
  [ПРЕДУПРЕЖДЕНИЕ] «ответ поверхностный — дожать исследование»
  (non-blocking, в сводке).
- [x] 3.1 Contract tests (TEST FIRST): presence-contract на SKILL.md —
  PACKS RULE (три фиксированные точки, запрет interleaving; Self-Grill exempt from fixed-pack timing, but one tool invocation = one round and multiple related questions per round are allowed); «вопросов больше нет» предшествует «Могу ли я начинать?»;
  RESTATE-THE-ANSWER; ПДн business-only (только бизнес-ТЗ);
  NEW-OBJECT-NAMES exception (USER-ONLY, до §6, не в Шаге 7).
- [x] 4.1 Зеркала (scripts → конвейер/ и ~/.agents/skills/tz-rezultat-hz/
  полное дерево), sync_check «чисто», полный suite,
  openspec validate question-packs-batching --strict, коммит.
## 3. Follow-up: Step 3 ownership reconciliation

- [ ] 3.1 Move samples pack from Step5 to the end of production Step3,
  after sample/project confirmation and before Step4 extract.
- [ ] 3.2 Relocate only the PII-mode and unresolved target-code questions
  from §2 to Step3; preserve every other fixed prompt and option verbatim.
- [ ] 3.3 Business-ТЗ asks PII once; technical-ТЗ records `sanitize` with
  no PII question. Persist target code/PII/scope/sample choice before extract.
- [ ] 3.4 Add contract coverage for Step3-only ownership and no Step5 repeat.