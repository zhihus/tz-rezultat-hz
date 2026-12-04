# Design: unica-initial-setup-process

## Context

Агент сегодня приступает к анализу ТЗ, опираясь на preflight (`[OK] Unica link` +
`[OK] Unica session`) и на `unica-first-call-order` (первый живой вызов
`unica.search` сразу после зелёного preflight). Между этапами нет единой
формализованной последовательности: обнаружение source sets, создание
`v8project.yaml`, Git/политики и финальные проверки идут неявно. Подробнее —
`references/unica-setup.ru.md` и существующие изменения
`unica-first-call-order` / `unica-live-session-warmup` / `preflight-algorithm-fixes`.

## Goals / Non-Goals

**Goals:**
- Единый 11-стадийный процесс первоначальной подготовки и проверки Unica с
  явными условиями перехода и блокирующим завершением.
- Двухфазный Preflight (Phase A без `v8project.yaml`, Phase B с проверкой).
- Разделение `find_config.py`: регистрация в projects.yaml — только регистрация и выбор проекта; создание `v8project.yaml` — стадия агента по фактическим данным `unica.view` (не локальный скан).
- Фазовая проверка deps манифеста (A/B).
- Согласование смежных изменений (10+) без противоречия.
- Актуальные контракты Unica (версия определяется фактически установленной) (`unica.view` — обзор, `unica.search` —
  индексация, `unica.check` — все страницы, MCP Tasks / `unica.task.*`).

**Non-Goals:**
- Не менять рантайм-скрипты/документацию/тесты в этом change (только OpenSpec).
- Не вводить новый рантайм/процесс прогрева.
- Не закрепить версию плагина как постоянную.

## Decisions

1. **Порядок как OpenSpec + regression-тесты, а не рантайм-оркестратор.**
   Процесс живёт на стороне агента/сессии и требует решений пользователя
   (перезапуск, подтверждение путей).

2. **11 стадий, два режима (первоначальная подготовка / обычный запуск).**
   Обычный запуск не повторяет обнаружение/настройку, если артефакты не
   изменились; новая MCP-сессия всегда перепроверяет Phase A и готовность
   RAM-индекса.

3. **Первый живой вызов — `unica.view {}`; индекс инициируется `unica.search`.**
   `unica.view` — обзор структуры (НЕ механизм прогрева). `unica.search` —
   только после создания/подтверждения `v8project.yaml` и Git-шага.

4. **Двухфазный Preflight.** Phase A — локальная инфраструктура (плагин, версия,
   runtime, компоненты, MCP-связь, активная сессия) без `v8project.yaml`;
   Phase B — конфигурация и Git-политики. Handshake ≠ готовность. Отложенная
   проверка Phase B — явный статус, исполняется на своей фазе. Обязательная
   запись не может быть отключена через `enabled: false` (FAIL).

5. **`find_config.py` — только регистрация конфигурации→проекта.** `find_config.py` НЕ создаёт и НЕ исправляет `v8project.yaml` (это стадия агента по фактическим данным `unica.view`). Локальное сканирование не считается обнаружением. Exit 42 удалён из контракта: скрипт либо регистрирует/находит (exit 0), либо ошибается (ненулевой код с диагностикой); создание `v8project.yaml` не привязан на exit-коды скрипта. Пути/source sets/форматы — из `unica.view`.

6. **Фазовая проверка deps.** Записи маркируются фазой (A/B). Phase A не
   блокируется отсутствием `v8project.yaml`. Phase B проверяет наличие и
   корректность. Отложенная запись — явный статус, выполняется на своей фазе.

7. **Git/политики как отдельная стадия.** `git init` только в подтверждённом
   корне; запрет вложенного/родительского репозитория; индекс — `.gitignore`,
   `.gitattributes`, `v8project.yaml` (не local.yaml, не вся выгрузка);
   EOL-нормализация точечная; пути внутри workspace, без `..`, без обхода через
   symlink/reparse point. `repositoryReady` — явное требование.

8. **Ожидание по фактическому контракту:** native MCP Tasks если хост поддерживает,
   иначе `unica.task.get`/`unica.task.result` (≤ 7000 мс) / `unica.task.cancel`;
   после разрыва соединения — тот же taskId; `dependencyPending`/`indexing` —
   локальная ограниченная политика backoff с конечным лимитом попыток/времени
   (НЕ интервал Unica; конкретные числа — implementation parameters); при исчерпании —
   блокировка с причиной пользователю; доставка движка
   (`work.status=working` + `retryAfterMs`) — отдельный механизм, следовать
   retryAfterMs; `provider_absent` → передача пользователю. Никакого 7 с/900 с.

9. **Критерии готовности:** контрольный BSL-символ, полученный из фактического `unica.view {}` + `unica.view {at}` (`corpus: text` + `role: symbol`); пустой результат ≠ готовность; `unica.check` — все страницы
   до `page.stoppedBy: complete`; `ready` vs `repositoryReady`; `ok:true` при
   `status: failed`/`NotRun`/незавершённом Task ≠ успех.

10. **Resume/новая сессия:** `check_progress.py` первым; подтверждение Phase A;
    проверка текущего workspace через `unica.view {}`; контрольный поиск (RAM-индекс).
    Постоянные артефакты — проверяемый стейт (изменились — повтор соответствующей
    стадии); готовность RAM-индекса — текущим вызовом, НЕ постоянным стейтом и НЕ
    запись в `прогресс.json`.

11. **Версии плагина без закрепления:** фактически установленная стабильная
    версия + runtime manifest; после реального обновления — свежая задача ZCode
    и однократная проверка словаря операций через `unica.run {}`.

## Risks / Trade-offs

- [OpenSpec-согласование 10+ изменений] → матрица изменений + проверка
  `openspec validate --strict` каждого изменения; явные MODIFIED deltas там,
  где есть target spec, прямой редактирование in-flight иначе.
- [Контракт Unica может измениться] → запреты на закрепление версии; проверка
  словаря операций после обновления.
- [Согласование без артефактов исходников] → explicit unknowns (см. Open Questions).

## Migration Plan

Только OpenSpec: specs + proposal + design + tasks + смежные изменения в той же
ветке (`spec/unica-initial-setup-process`). Без изменения кода/документации/
тестов. Зеркала и тесты обновляются в фазе реализации (отдельной задачей).
Откат — откат документации.

## Open Questions

- Точная политика backoff (интервал/попытки) — открыта, определяется реализацией;
  локальная политика не приписывается Unica.
- Ожидаемая структура runtime manifest и её ключ для версии — открыто (нужен
  фактический артефакт).

## Persistent artifact fingerprinting

Resume fingerprints cover settings.yaml, projects.yaml, v8project.yaml,
v8project.local.yaml, .gitignore and .gitattributes (SHA-256 of exact bytes,
with explicit present/absent state), plus Git root identity digest, HEAD,
git write-tree and SHA-256 of raw tracked-worktree diff (`git diff --raw -z --no-abbrev HEAD`). The progress file stores
digests only, never contents, credentials or raw local paths. A baseline is
advanced only after the owning setup stage succeeds; legacy missing baselines
force revalidation. Git-only policy changes repeat Git and unica.check stages,
not source discovery. Source/project changes repeat dependent workspace,
search and check stages.
