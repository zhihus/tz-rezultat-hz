# Tasks

- [x] 1.1 deps.template.ru.yaml: шаблон с ровно двумя словами в шапке, без
  статусов/комментариев/путей/TODO.
- [x] 1.2 check_deps в preflight.py: шаблон + shipped-файл, плоский отчёт,
  version-consistency [FAIL].
- [x] 1.3 SKILL.md: упоминание проверки зависимостей рядом с check_skills.
- [x] 1.4 Тест-first тесты (негатив/позитив) для check_deps.
- [x] 1.5 sync_check «чисто» + зеркала + коммит.
- [ ] 1.6 Phased records + shipped-файл: template rows carry `phase: A|B`;
  gen_deps.py генерирует `references/deps.yaml` из шаблона (единственный
  источник истины для Preflight; per-project экземпляр отменяется); check_deps
  runs phase A in Phase A (B records → явный `[DEFERRED]`, не блокер, никогда не
  PASS/SKIP/silent) и phase B после `unica.view`; отложенная проверка никогда
  не считается выполненной (без Phase B переход к анализу запрещён);
  required rows cannot be disabled via `enabled: false`.
- [ ] 1.7 Phase A/B tests: phase A deferred-B case, missing shipped file case,
  required-disabled case, Phase B validation after unica.view.
