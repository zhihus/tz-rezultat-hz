# Tasks

Выполнение строго последовательное. Подробные scope, зависимости, списки файлов, тесты, лимиты и критерии каждой волны определены в execution-waves.md. Этот файл — только чек-лист фактического прохождения; его порядок нормативен.

## Правила

- Одна волна за один запуск локального агента; после неё остановиться.
- Следующая волна разрешена только после завершения предыдущей, успешных целевых тестов и отдельного commit.
- Не превышать лимит карточки: обычно 1–3 исходных файла, до 4–5 связанных тестов, максимум 8 изменяемых tracked-файлов.
- Рабочий контекст: цель до 20 000 токенов, предупредительный порог 25 000, жёсткий предел 30 000. Не загружать весь репозиторий и не использовать 130 000 как рабочий бюджет.
- Новая зависимость, противоречие или недоказанная возможность Unica — STOP; сначала обновить матрицу и граф волн.
- Падающий тест оставляет текущую волну незавершённой. Нельзя переходить дальше или объявлять пропуск успешным результатом.
- Работать только в ветке spec/unica-initial-setup-process; один отдельный commit на завершённую волну.

## Последовательность

- [ ] W00. Проверить branch/HEAD, чистоту дерева, OpenSpec и baseline.
- [ ] W01. Реестр зависимостей и генерация deps.yaml.
- [ ] W02. Общий контракт Preflight, verdicts, exits и check_write.
- [ ] W03. Базовые host-level проверки Phase A.
- [ ] W04. Остальные host-level проверки Phase A.
- [ ] W05. Unica Phase A, активная сессия и same-run handoff.
- [ ] W06. find_config: association/selection и exit contract.
- [ ] W07. Финальный read-only Phase B после workspace preparation.
- [ ] W08. Первый unica.search и ожидание native task.
- [ ] W09. Control search, полная пагинация unica.check и metadata readiness.
- [ ] W10. Progress fingerprints, source inventory и resume.
- [ ] W11. Stage 11 gates и протокол пользовательских сообщений.
- [ ] W12. Step 3 samples pack: подтверждение, PII/code и persistence.
- [ ] W13. Extraction/build handoff и блокировка неполного состояния.
- [ ] W14. Основные инструкции агента.
- [ ] W15. Question packs, Harness и пользовательский process guide.
- [ ] W16. Scripts README, maintainer/user docs и llms.txt.
- [ ] W17. Generated mirror и установленная копия skill.
- [ ] W18. Полная интеграционная проверка, сборка и закрытие.

## Финальный критерий

- [ ] Все волны W00–W18 завершены в указанном порядке.
- [ ] Все focused и full regression tests выполнены; команды и результаты записаны.
- [ ] openspec validate --strict, sync_check.py и scripts/build_release.py выполнены.
- [ ] Нет неподтверждённых PASS, неучтённых dependencies, противоречащих operational instructions или mirror drift.
- [ ] Полный набор wave commits находится в текущей ветке.
