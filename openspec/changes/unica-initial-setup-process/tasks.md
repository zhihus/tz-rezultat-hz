# Tasks

Выполнение строго последовательное. Подробные scope, зависимости, списки файлов, тесты, лимиты и критерии каждой волны определены в execution-waves.md. Этот файл — только чек-лист фактического прохождения; его порядок нормативен.

## Правила

- Одна волна за один запуск локального агента; после неё остановиться. Исключение: явно разрешённый пользователем последовательный батч (например, W09+W10 в одном запуске) — каждая волна батча проходит свои тесты, получает свою [x] и свой отдельный commit; следующая волна батча начинается только после завершения предыдущей и её commit.
- Следующая волна разрешена только после завершения предыдущей, успешных целевых тестов, отметки [x] в tasks.md и отдельного commit.
- W06R — обязательная retroactive correction к W06: W11 и дальнейшие волны, а также live Phase A/Unica workspace run не начинаются, пока W06R не принят.
- Не превышать лимит карточки: обычно 1–3 исходных файла, до 4–5 связанных тестов, максимум 8 изменяемых tracked-файлов. Исключение W02, согласованное пользователем: до 13 канонических/негенерируемых tracked-файлов; 3 обязательных точных GENERATED mirrors включаются сверх этого лимита в тот же commit.
- Рабочий контекст: цель до 20 000 токенов, предупредительный порог 25 000, жёсткий предел 30 000. Не загружать весь репозиторий и не использовать 130 000 как рабочий бюджет.
- Новая зависимость, противоречие или недоказанная возможность Unica — STOP; сначала обновить матрицу и граф волн.
- Падающий тест оставляет текущую волну незавершённой. Нельзя переходить дальше или объявлять пропуск успешным результатом.
- Перед любой волной, проверкой или приёмкой проверить активный checkout: ветка строго `spec/unica-initial-setup-process`, HEAD зафиксирован, дерево чистое. Другая ветка, detached HEAD или грязное дерево — STOP до тестов/аудита; временный worktree не обходит gate. Не переключаться автоматически; синхронизация/переключение выполняются отдельной явно порученной задачей. Один отдельный commit на завершённую волну.

## Последовательность

- [x] W00. Проверить branch/HEAD, чистоту дерева, OpenSpec всех затронутых active changes; зафиксировать baseline в `openspec/changes/unica-initial-setup-process/validation-baseline.json` (создаётся и коммитится в W00).
- [x] W01. Реестр зависимостей и генерация deps.yaml.
- [x] W02. Общий контракт Preflight, verdicts, exits и check_write.
- [x] W03. Базовые host-level проверки Phase A.
- [x] W04. Skill и pinned dependencies Phase A.
- [x] W05. Platform tools, renderer и process cleanup Phase A.
- [x] W06. Unica Phase A, активная сессия и same-run handoff.
- [x] W07. find_config: association/selection и exit contract.
- [x] W08. Финальный read-only Phase B после workspace preparation.
- [x] W09. Первый unica.search и ожидание native task (backoff вариант C: retryAfterMs 1–30 с, fallback 2/4/8/16/30 с с потолком 30 с, ≤20 опросов и ≤5 мин; waitMs native task API не более 7000 мс, polling по той же сохранённой taskId).
- [x] W10. Control search, полная пагинация unica.check и metadata readiness.
- [ ] W06R. Корректирующее закрытие полного набора Unica runtime dependencies; обязательно до W11 и до возобновления live Phase A/Unica workspace calls.
- [ ] W11. Progress fingerprints, source inventory и resume (зависит от W06R) (symlink/reparse escape за пределы workspaceRoot не допускается; отсутствие/нестабильность — INCOMPLETE).
- [ ] W12. Stage 11 gates и протокол пользовательских сообщений.
- [ ] W13. Step 3 samples pack: подтверждение, PII/code и persistence.
- [ ] W14. Extraction/build handoff и блокировка неполного состояния.
- [ ] W15. Основные инструкции агента.
- [ ] W16. Question packs, Harness и пользовательский process guide.
- [ ] W17. Scripts README, maintainer/user docs и llms.txt.
- [ ] W18. Generated mirror и установленная копия skill.
- [ ] W19. Полная интеграционная проверка, сборка и закрытие (validate --strict сравнить с baseline-файлом `validation-baseline.json`; новые WARNING/ERROR — blocker).

## Финальный критерий

- [ ] Все волны W00–W19 и обязательная corrective wave W06R завершены в указанном порядке.
- [ ] Все focused и full regression tests выполнены; команды и результаты записаны.
- [ ] openspec validate --strict (сравнение с W00 baseline: новые WARNING/ERROR — blocker), sync_check.py и scripts/build_release.py выполнены.
- [ ] Нет неподтверждённых PASS, неучтённых dependencies, противоречащих operational instructions или mirror drift.
- [ ] Полный набор wave commits находится в текущей ветке.
