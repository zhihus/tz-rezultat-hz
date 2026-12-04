# Tasks

> Checked entries are historical delivery records. Task 6.2 records the
> original placement of the target-code prompt in §2; the later
> unica-initial-setup-process follow-up moves it to the Step3 samples pack.

TEST FIRST: красный тест → фикс → зелёный; зеркала + sync_check на
каждый коммит; группы = коммиты.

## 1. P1 — титул [КОД] на обоих путях extract

- [x] 1.1 Красный: одиночный extract --pii keep → в title_block литерал,
  токена нет; зелёный: `_tokenize_code_title` в extract_one.

## 2. P2 — линт: скобки в тексте

- [x] 2.1 Красный: «Паллет [УЛ] обнаружен» в теле → lint FAIL со строкой;
  зелёный + разрешённые: «Рисунок - 3», «[уточнить по конфигурации: …]»,
  «[КОД]» → PASS.

## 3. P3 — check_map: ПВХ + заимствованные

- [x] 3.1 Красный: G7 FAIL на заимствованном (есть в cf) «доработка»
  без префикса; зелёный: префикс не требуется.
- [x] 3.2 Красный: kind «ПланВидовХарактеристик» → G8/G9 «не найден»;
  зелёный: lookup/дуги/схема знают ПВХ.

## 4. P4 — СВЕРКА/РАЗВОДКА

- [x] 4.1 Красный: пары разных родительских разделов печатаются;
  зелёный: отсев. Красный: вариативность плотности печатает вопрос;
  зелёный: [РАЗВОДКА-OK] без вопроса.

## 5. P5 — пути

- [x] 5.1 verify_template/tz_tool: поиск format-agent от work root;
  красный: вызов из подпапки FAIL → зелёный PASS (юнит на find).
- [x] 5.2 render_md -o: папка → файл внутрь; несуществующая → ошибка.
- [x] 5.3 check_layout: точные пути в FAIL; «перенеси вручную» для
  папок в тз/.

## 6. P6/P7/P8 — документы и мелкие фиксы

- [x] 6.1 SKILL.md: A1 (один вызов = один раунд; несколько вопросов
  одного раунда разрешены; следующий раунд — после обработки ответов), A2 (Четвёртое
  правило о содержании), A6 (inline-пометки), A3 (триггер реквизита),
  P6 (не-блокирующий фолбэк в unica-setup), P8 (doc_type в Шаге 5).
- [x] 6.2 question-packs §2 п.4 (КОД нового ТЗ) — дополнение; тест
  вербатим-целостности старых пунктов.
- [x] 6.3 init_project: не печатать «НОВОЕ ТЗ» по кодам образцов;
  красный тест.

## 7. Закрытие

- [x] 7.1 Полный suite; presence-тесты зелёные.
- [x] 7.2 Скриптовый прогон extract→build→verify на образцах: гейты
  PASS без ручных обходов (overrides для титула не нужен).
- [x] 7.3 Зеркала + sync_check «чисто» + коммит; openspec validate.

## 8. Follow-up: samples-pack ownership update

- [ ] 8.1 Reconcile the historical P7 code question: it no longer belongs to
  Step2 §2; move unresolved target code to the Step3 samples pack.
- [ ] 8.2 Move the business-TZ PII choice from §2 to Step3; technical-TZ
  records `sanitize` without a question.
- [ ] 8.3 Preserve the existing rule that init_project MUST NOT label sample
  filename codes as new target TZs. Sample codes are reference identifiers;
  target code comes from manifest or explicit user answer.
- [ ] 8.4 Keep all other fixed question wording/options unchanged and add
  process/question-pack regression coverage.