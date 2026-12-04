# Tasks

- [x] 1.1 deps.template.ru.yaml: шаблон с ровно двумя словами в шапке, без
  статусов/комментариев/путей/TODO.
- [x] 1.2 check_deps в preflight.py: шаблон + экземпляр, плоский отчёт,
  version-consistency [FAIL].
- [x] 1.3 SKILL.md: упоминание проверки зависимостей рядом с check_skills.
- [x] 1.4 Тест-first тесты (негатив/позитив) для check_deps.
- [x] 1.5 sync_check «чисто» + зеркала + коммит.
- [ ] 1.6 Phased records: template rows carry `phase: A|B`; check_deps runs phase A in Phase A (B records → `deferred` status, non-blocking) and phase B after `unica.view`; missing phase B file never blocks Phase A; required rows cannot be disabled via `enabled: false`.
- [ ] 1.7 Phase A/B tests: phase A deferred-B case, missing instance in Phase A, required-disabled case, Phase B validation after unica.view.
