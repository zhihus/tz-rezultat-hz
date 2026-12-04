# Tasks

TEST FIRST: красный тест → фикс → зелёный; зеркала + sync_check на каждый
коммит.

## 1. Regression-тест порядка первоначальной подготовки Unica

- [ ] 1.1 Красный тест `tests/test_unica_initial_setup.py` (если нет —
  создать): маркеры порядка стадий (инфраструктура → обнаружение
  (`unica.view`) → `v8project.yaml` → Git/политики → `unica.search` → ожидание
  (MCP Tasks / `unica.task.*`) → контрольный поиск → `unica.check` всех
  страниц → разрешение анализа) присутствуют в SKILL.md/step-protocol.ru.md/
  process.md; запреты закреплены (`unica.view` НЕ как прогрев; нет фиксированных
  интервалов опроса; `unica.check` — все страницы; обход Unica запрещён; локальное
  сканирование как замена — запрещено; `v8project.local.yaml` не коммитится).
- [ ] 1.2 Тест проходит (зелёный) после правки документации.

## 2. Документация порядка первоначальной подготовки

- [ ] 2.1 SKILL.md Step 1: новый пункт «INITIAL SETUP (Unica)» — 9 стадий с
  явными условиями перехода и блокирующим завершением; handshake ≠ готовность;
  запрет аналитических действий до завершения.
- [ ] 2.2 step-protocol.ru.md: то же (зеркало SKILL.md).
- [ ] 2.3 process.md Step 1 Exit: индекс подтверждён валидным контрольным
  поиском; `unica.check` (все страницы) последним действием перед Step 2.
- [ ] 2.4 process-ru.md: то же (зеркало для пользователя).
- [ ] 2.5 unica-setup.ru.md: §«Initial setup» — 9 стадий, запреты,
  машинно-зависимые параметры в `v8project.local.yaml`, контракт с
  `find_config.py` (exit 42 → перезапуск → повтор всей первоначальной
  подготовки).

## 3. .gitignore/.gitattributes и индекс

- [ ] 3.1 Проверить `.gitignore`/`.gitattributes` проекта: точечные правила,
  текстовые ресурсы не бинарные, `v8project.local.yaml` и выгрузка исключены.
- [ ] 3.2 Убедиться, что в индекс добавлены `.gitignore`, `.gitattributes`,
  `v8project.yaml` (не `v8project.local.yaml`); `git add --renormalize` для EOL.

## 4. Зеркала и регрессия

- [ ] 4.1 Зеркала `конвейер/` + `~/.agents/skills/tz-rezultat-hz/` в том же
  коммите; `sync_check.py` → «чисто».
- [ ] 4.2 Полный regression: `portable/python/python.exe tests/run_all.py`.

## 5. Закрытие

- [ ] 5.1 OpenSpec validate (`openspec validate unica-initial-setup-process
  --strict`).
- [ ] 5.2 Коммит(ы) + push в рабочую ветку.

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
