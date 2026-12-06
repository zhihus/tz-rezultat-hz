# Tasks

## Часть A — skill-rules (wording)
- [x] 1.1 SKILL.md: Step 2 п.4а и Step 7 п.4 — кольцо Rule4↔slots↔F2
  (незаполненный слот после §6 — декларативно + исследование.md/отчёт;
  исключение — имя нового интерфейсного объекта = USER-ONLY ДО §6);
  Step 5 п.2 — «N = номер пересборки артефактов, не версия навыка».
- [x] 1.2 oneshots-tech.ru.md: O5u (Событие/Алгоритм), O11 (движения =
  таблица-мэппинг), O12 (роль → команда), пометка «в образцах частично
  (пример-А, пример-Б); при отсутствии — user-ваншот».
- [x] 1.3 writer-profiles.ru.md §4.2: иерархия условий (уровни 1/2/3,
  маркер уровня; переформулировка O8), раздел новых ролей (только новые/
  изменения), антил-словарь «по табличной части X» → «по данным
  табличной части X» + обязательный раздел антил-словаря в скелете
  минипрофиля (gen_miniprofiles).
- [x] 1.4 tech-tz-map.ru.md: качество what (≤12 слов, без условий) —
  wording для G20.

## Часть B — check_map (TEST FIRST)
- [x] 2.1 Красные тесты: what >12 слов и what с «если/когда/при…» → G20
  FAIL; короткий what → PASS.
- [x] 2.2 Красные тесты: форм-путь «Обработка.X.Форма.Y» в backend.target
  резолвится (Forms/<Y> внутри X, ext first); G7-синоним==имя при
  подтверждении выгрузкой → PASS; синоним с префиксом → FAIL; синоним с
  постфиксом (synonym_postfix) → PASS.
- [x] 2.3 check_map: G20 (качество what), форм-пути в _collect_refs, G7-
  синоним по выгрузке + префикс/постфикс (spec.meta.naming.synonym_postfix).
- [x] 2.4 Зелёный + регресс test_check_map_g9_new, test_run59_p3_checkmap.

## Часть C — lint_draft (TEST FIRST)
- [x] 3.1 Красные тесты: ПВХ-обёртка MetaDataObject → ChartOfCharacteristicTypes
  → Properties/Name находится (рткНастройки); одиночный тег — тоже.
- [x] 3.2 Красные тесты: G19 — «табличная часть X»/колонка в черновике,
  которой нет в выгрузке → FAIL; существующая → PASS.
- [x] 3.3 lint_draft: _config_lookup ПВХ-обёртка + G19 (TabularSections/
  attributes/columns).
- [x] 3.4 Зелёный + регресс G6-тестов.

## Часть D — CLI-флаги и whitelist (TEST FIRST)
- [x] 4.1 Красные тесты: final_gate --work (поиск format-agent:
  <work>/format-agent-skill, <work>/.zcode/skills/format-agent-skill, cwd);
  tz_tool build --pii {sanitize,keep} → build_from_spec; check_description
  --text «<описание>» создаёт файл; check_layout не WARN-ит
  вопросы_ответы_<КОД>.md / дифф_разделов.md на уровне versions/<КОД>/.
- [x] 4.2 final_gate.py: флаг --work; tz_tool.py: build --pii;
  check_description.py: --text; check_layout.py: whitelist версионированных
  артефактов.
- [x] 4.3 Зелёный + регресс suite.

## Часть E — новые скрипты (TEST FIRST)
- [x] 5.1 Красные тесты: diff_description.py — старое vs новое описание →
  только изменённые фрагменты; preflight path guard — cf/cfe резолвятся в
  абсолютные, проверяются, печатают «--config ext=... --config main=...»;
  отсутствующий путь → явный FAIL ДО гейтов.
- [x] 5.2 diff_description.py (новый) + preflight path guard.
- [x] 5.3 Зелёный + регресс suite.

## Закрытие
- [x] 6.1 Приёмка: check_map/lint/final_gate на артефактах живого прогона
  sample-workspace/projects/Организация-А/versions/DOC-TEST-001/version-2
  (вердикты не хуже текущих); полный suite.
- [x] 6.2 Зеркала (scripts + yaml → конвейер/ и ~/.agents, full tree),
  sync_check «чисто», openspec validate, коммит.