# Tasks

- [x] 1.1 OpenSpec deps-walk: proposal → specs → design → tasks (validate).
- [x] 1.2 Перепись шаблона (unica первым) + gen_deps.py (генератор).
- [x] 1.3 Тест-first: тесты генератора + check_deps (red → green).
- [x] 1.4 Переписать check_deps + разбить check_skills/check_runtime на
  per-row фрагменты + новые powershell/wscript шаги.
- [x] 1.5 main(): harness → find_config → check_deps → check_write →
  settings/format_agent/projects/samples/layout; убрать индивидуальные
  вызовы check_runtime/check_skills/check_word_com/check_libreoffice.
- [x] 1.6 SKILL.md: рабочий файл, enabled/SKIP, генерация из шаблона.
- [x] 1.7 Зеркала конвейер/ + ~/.agents/skills/tz-rezultat-hz/ + sync_check
  «чисто».
- [x] 1.8 Полный прогон tests/run_all.py; один коммит.
- [ ] 1.9 Phase A/B split: каждая строка несёт `phase: A|B`; unica plugin-строка — link+handshake БЕЗ blocking warm-up; v8project.yaml-строка — Phase B; enabled:false обязательных строк → [FAIL]. Тесты.
- [ ] 1.10 Согласование с unica-initial-setup-process: Phase B deps-проверка после unica.view; тест на явный `[DEFERRED]` B-строки в Phase A (никогда [SKIP]/[PASS]; отложенная проверка не считается done).
