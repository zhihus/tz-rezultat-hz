# Proposal: deps-walk

## Why
Шаблон зависимостей (`deps.template.ru.yaml`) существует, но preflight
не использует его как диспетчер проверок: порядок, глубина и выбор
«запускать ли проверку» живут в коде main(). Ручное управление — отключать
одну строку и не ломать остальные — невозможно. Нужна единая точка истины:
файл со строками, у каждой — флаг enabled, и preflight проходит его по
порядку.

## What Changes
- Шаблон `references/deps.template.ru.yaml` ПЕРЕСТАВЛЕН: unica-группа первой
  (unica MCP plugin → unica runtime (unica.exe) → v8project.yaml), затем
  skills, runtime, rendering, tools. Unica — первая проверка, до Unica-блоков
  ничего не идёт.
- Новый `scripts/gen_deps.py`: генерирует `references/deps.yaml` из шаблона
  (тот же состав + `enabled: true` у каждой строки). Готовый файл коммитится,
  руками не правится, публикуемый файл всегда соответствует шаблону.
- preflight `check_deps(work)` переписан: читает готовый файл из skill dir,
  проходит по строкам В ПОРЯДКЕ ФАЙЛА; `enabled: false` → `[SKIP]` (пропуск
  ТОЛЬКО этого фрагмента); `enabled: true` → конкретный фрагмент проверки
  (grilling/tz-1c-style/tz-rezultat-hz → per-skill шаг; bootstrap → python
  runtime; pinned packages → import probe; unica plugin → plugin link +
  handshake + blocking warm-up; unica runtime → наличие unica.exe;
  v8project.yaml → существование в work folder; word COM / libreoffice /
  powershell / wscript → свои шаги).
- check_skills разбит на per-skill шаги; check_runtime разбит на
  python-runtime и pinned-packages; добавлены новые шаги powershell и wscript.
- Старый workdir-экземпляр `<workdir>/deps.yaml` убираем — префлайт работает
  только с готовым файлом, входящим в поставку скилла.
- SKILL.md: рабочий файл, семантика enabled/SKIP, генерация из шаблона.
- Зеркала конвейер/ + ~/.agents/skills/tz-rezultat-hz/ + sync_check «чисто».

## Impact
- `.zcode/skills/tz-rezultat-hz/references/deps.template.ru.yaml` (перепись),
  `references/deps.yaml` (генерируется), `scripts/gen_deps.py` (новый),
  `scripts/preflight.py`, `SKILL.md`, `tests/test_deps_walk.py` (новый),
  зеркала.
