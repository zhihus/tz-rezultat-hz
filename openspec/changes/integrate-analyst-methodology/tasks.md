# Tasks

> Checked entries record the original methodology delivery. The current
> Step3 samples-pack ownership exception is specified by the follow-up
> reconciliation in section 5 and supersedes the blanket wording of task 2.2.

TEST FIRST: каждый фикс — красный тест → зелёный; зеркала + sync_check
на каждый коммит.

## 1. Артефакт и check_layout

- [x] 1.1 Красный тест: `исследование.md` в кухне версии даёт WARN «не кухонный»; зелёный — KITCHEN += исследование.md (check_layout.py)

## 2. Вопрос-паки и SKILL.md (методология)

- [x] 2.1 Красный presence-тест: §6 с гейт-вопросом отсутствует в question-packs, SKILL.md не содержит «один вопрос за раз» и «Переходим к написанию ТЗ»; зелёный — добавить §6 (verbatim: «Описание скорректировано — переходим к написанию ТЗ?» / «Да, переходи к ТЗ» / «Нет, сначала правки») и переписать Шаг 2: п.1а глубокое исследование (формы целиком, трассировка процедур/функций, зависимости/пересечения, побочные эффекты, варианты решений с плюсами/минусами/последствиями), п.2 Self-Grill с правилом «один вызов = один раунд; несколько вопросов одного раунда допустимы», п.3а точечное доп. исследование, п.4а исследование.md + скорректированное описание, п.4б гейт §6; ЧЕТВЁРТОЕ ПРАВИЛО → «ноль вопросов ПОСЛЕ гейта ТЗ»
- [x] 2.2 Проверить отсутствие дублей/конфликтов: мегапакет §2 verbatim не задвоен, ПДн/ограничения/передача контента без изменений, дисциплина Юники не дублируется (только ссылка)

## 3. Защита и тестирование

- [x] 3.1 Полный suite run_all.py — регрессий нет (44/44 база + новые тесты)
- [x] 3.2 Presence-тесты подтверждены зелёным; KITCHEN-тест зелёный
- [x] 3.3 Интеграционная проверка Юники возможна/невозможна — зафиксировать результат честно (живой unica_search на sample-workspace, где возможно)

## 4. Закрытие

- [ ] 4.1 Зеркала конвейер/ + ~/.agents, sync_check «чисто», коммит
- [ ] 4.2 Актуальность документации: SKILL.md/question-packs согласованы между собой; openspec validate

## 5. Follow-up reconciliation: samples-pack ownership

- [ ] 5.1 Narrow the blanket verbatim-preservation requirement: relocate
  only PII (§2 п.2) and unresolved target-code (§2 п.4) prompts into the
  production Step3 samples pack; preserve every other §1–§5 prompt/option.
- [ ] 5.2 PII question remains business-ТЗ-only; technical-ТЗ explicitly
  records `sanitize` before Step4 extract.
- [ ] 5.3 Reconcile proposal/design/spec/tasks and tests with the revised
  source question-pack contract; retain Stage10 → description → scan →
  research → Self-Grill → content pack → consistency → §6 ordering.