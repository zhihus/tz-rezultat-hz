# Spec Delta

## ADDED Requirements

### Requirement: Локальный архитектурный Roadmap проекта

Проект `tz-rezultat-hz` MUST вести локальный архитектурный Roadmap
(`docs/architecture/tz-rezultat-hz/architecture-roadmap.ru.md`),
регистрирующий запланированные архитектурные работы. Roadmap MUST быть
dev-only (не входить в публичный экспорт) и MUST NOT размещаться вместе с
документами других продуктов (Nakidka Agent Harness) или смешиваться с
ними.

#### Scenario: регистрация новой работы
- **WHEN** появляется новая запланированная архитектурная работа проекта
- **THEN** в Roadmap добавляется запись со статусом и ссылкой на её
  документ; дублирующая запись не создаётся

#### Scenario: независимость продуктов
- **WHEN** работа относится к `tz-rezultat-hz`
- **THEN** она регистрируется в Roadmap `tz-rezultat-hz`, а не в
  документах Nakidka Agent Harness

### Requirement: Регистрация оптимизации расхода контекста format-agent

Запланированная оптимизация расхода контекста и стоимости вызовов LLM в
интеграции `format-agent-skill` MUST быть зарегистрирована в Roadmap со
статусом «Запланировано». Объект MUST быть зафиксирован как
`format-agent-skill` на upstream commit
`8dd726caba43953579d386339765b9613ca6bd58` (закреплён в `bootstrap.py`).
Полный результат аудита MUST храниться отдельным документом
(`docs/architecture/tz-rezultat-hz/format-agent-context-optimization-audit.ru.md`),
на который ссылается запись Roadmap.

#### Scenario: чтение регистрации
- **WHEN** агент открывает запись в Roadmap
- **THEN** он видит статус, объект и ссылку на полный отчёт аудита

#### Scenario: объём и не-цели
- **WHEN** агент читает отчёт аудита
- **THEN** он видит предполагаемые изменения, что не планируется к
  реализации, порядок реализации, критерии приёмки и ограничения

#### Scenario: отсутствие реализации
- **WHEN** это изменение выполняется
- **THEN** исходники `format-agent`, код проекта и upstream-commit не
  изменяются; оптимизации не выполняются
