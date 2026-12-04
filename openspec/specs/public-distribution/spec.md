# public-distribution Specification

## Purpose
Определить дисциплину распространения продукта: единственный курируемый
исходный репозиторий разработки и курируемый публичный экспорт, разрешённый и
запрещённый состав экспорта, проверки перед публикацией, документированная
процедура и её обязательная ссылка из инструкций, а также защита
источников презентации через `.gitignore`.

## Requirements

### Requirement: Presentation screenshot sources are ignored

The presentation's source screenshots MUST NOT be committable: the
root-anchored pattern `/скриншоты-презентации/` MUST be present in
`.gitignore`. The pattern MUST be anchored to the repository root so a
same-named folder inside the skill (e.g. under `references/`) is not
hidden by it. The folder itself MUST stay on disk — ignoring is not
deleting or moving.

#### Scenario: a screenshot source would be committed

- **WHEN** `git check-ignore` is asked about
  `скриншоты-презентации/Скриншот1.jpg`
- **THEN** the path is ignored and `git status` does not list the
  folder as untracked

#### Scenario: a same-named folder deeper in the tree

- **WHEN** a folder named `скриншоты-презентации` exists inside the
  skill (not at the repository root)
- **THEN** it is NOT ignored — the pattern is root-anchored

### Requirement: Публикация только через экспорт-репозиторий

Публикация MUST выполняться исключительно из отдельного курируемого
экспорт-репозитория `tz-rezultat-hz-export` (GitHub
`zhihus/tz-rezultat-hz`, ветка `main`, remote `origin`), который имеет
собственную историю. Прямой push из dev-репозитория `dev-репозиторий`
MUST быть запрещён; коммиты dev-репозитория MUST NOT переноситься в
публичную историю; переписывание публичной истории и force push MUST быть
запрещены (допускается только fast-forward).

#### Scenario: попытка прямого push из dev
- **WHEN** агент собирается публиковать изменения
- **THEN** он работает в экспорт-репозитории; push из dev-репозитория не выполняется

#### Scenario: публичная история
- **WHEN** публикуется новый коммит
- **THEN** он добавляется поверх `origin/main` (fast-forward), история не переписывается

### Requirement: Разрешённый состав публичного экспорта

Экспорт MUST содержать только продуктовый состав:
`.zcode/skills/tz-rezultat-hz/` (включая `bundle/tz-1c-style/`),
`LICENSE`, `README.md`, `README.ru.md`, `THIRD-PARTY.md`,
`docs/process-ru.md`, публичный смоук-тест `tests/test_bootstrap.py`,
`.gitignore`, `.gitattributes`.

#### Scenario: сверка состава
- **WHEN** сверяется `git ls-files` экспорт-репозитория
- **THEN** он совпадает с разрешённым составом

### Requirement: Запрещённый состав публичного экспорта

Экспорт MUST NOT содержать: персональные данные и рабочие документы;
локальный runtime и `portable/`; временные файлы и staging; секреты и
локальные пути; `конвейер/`; внутренние dev-тесты (кроме публичного
`tests/test_bootstrap.py`) и `openspec/`; `AGENTS.md`, `llms.txt`,
`commit-rules.md`, `.llmignore`; посторонние компоненты; чужие закрытые
исходники.

#### Scenario: обнаружен запрещённый путь
- **WHEN** в `git ls-files` экспорта присутствует путь из запрещённого
  набора
- **THEN** публикация останавливается до удаления пути из экспорта

### Requirement: Проверки перед публикацией

Перед публикацией MUST выполняться: сверка состава (`git ls-files`),
проверка на ПДн/секреты существующим гейтом, проверка тестов подсистемы,
проверка отсутствия посторонних изменений (`git status`) и совпадения
локального экспорта с актуальным `origin/main`.

#### Scenario: обнаружены посторонние изменения
- **WHEN** в экспорт-репозитории есть незапланированные изменения или
  ПДн/секреты
- **THEN** публикация останавливается до устранения

### Requirement: Процедура публикации документирована

Процедура MUST быть закреплена в постоянном документе `PUBLISHING.md` в
корне dev-репозитория (в публичный экспорт не входит). Документ MUST
позволять будущему агенту определить правильный репозиторий и порядок
действий: разделение dev/public, единственный каталог публикации,
разрешённый и запрещённый состав, порядок переноса, правила публичной
истории, проверки, работа с `origin/main`, запрет прямого push из dev,
действия при расхождении историй, проверка результата после публикации.

#### Scenario: незнакомый агент читает документ
- **WHEN** агент планирует публикацию, прочитав `PUBLISHING.md`
- **THEN** он однозначно определяет экспорт-репозиторий и запрет push из dev

### Requirement: Инструкции ссылаются на процедуру публикации

`AGENTS.md` и `llms.txt` MUST содержать обязательное указание прочитать
`PUBLISHING.md` перед любыми действиями по публикации, экспорту,
синхронизации с GitHub или изменению публичной копии скилла, а также MUST
закреплять ограничения: dev-репозиторий не публикуется напрямую; публичная
копия — `tz-rezultat-hz-export`; GitHub `zhihus/tz-rezultat-hz`,
ветка `main`; публикация — только через утверждённую процедуру экспорта.

#### Scenario: агент планирует публикацию

- **WHEN** агент собирается публиковать, экспортировать или синхронизировать
  с GitHub
- **THEN** он находит в `AGENTS.md` и `llms.txt` указание сначала прочитать
  `PUBLISHING.md` и ограничения публикации

### Requirement: Навигационные файлы остаются dev-only

`AGENTS.md` и `llms.txt` MUST NOT входить в публичный экспорт.

#### Scenario: сверка состава экспорта

- **WHEN** проверяется `git ls-files` экспорт-репозитория
- **THEN** `AGENTS.md` и `llms.txt` в нём отсутствуют
