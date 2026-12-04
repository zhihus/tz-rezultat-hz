# Design

## Decisions

1. **One ready file (`references/deps.yaml`), generated** — из
   `deps.template.ru.yaml` (шаблон ровно один комментарий-шапка, без
   статусов/путей). Генератор (`scripts/gen_deps.py`) читает шаблон,
   пишет рабочий файл с `enabled: true` для каждой строки, в том же
   порядке. Готовый файл коммитится, руками не правится; sync_check/тесты
   проверяют соответствие шаблону.

2. **File order = check order** — в файле unica-группа первой. Проверка идёт
   в порядке строки файла; список в main() больше не управляется кодом.

3. **Per-row slices** — каждой строке соответствует конкретный фрагмент
   существующей проверки, не новая плоская версия:
   - grilling / tz-1c-style → per-skill шаги (раньше общий check_skills);
   - tz-rezultat-hz → self-check (папка скилла + SKILL.md);
   - bootstrap → python-runtime (фрагмент check_runtime);
   - pinned packages → import probe именно этих пяти пакетов (фрагмент
     check_runtime);
   - unica MCP plugin → `_check_unica_plugin_link` + `_check_unica_handshake`
     (БЕЗ прогрева: прогрев — первый живой unica.search в сессии, агент);
   - unica runtime → наличие unica.exe (легкая проверка, без handshake);
   - v8project.yaml → `_check_unica_v8project` (Phase B; в Phase A — явный `[DEFERRED]`, никогда [SKIP], никогда PASS);
   - word COM → check_word_com; libreoffice → check_libreoffice;
   - powershell / wscript → новые лёгкие шаги.

4. **Тяжёлая логика остаётся в main для независимости** — settings,
   format_agent, samples/projects layout, gen_py repair: не входят в файл.
   Исключение: unica handshake — тяжёлая проверка, входящая в файл (первая строка).

## Risks
- Разбиение check_skills и check_runtime на фрагменты может задевать
  внешние точки входа — тесты подтверждают.
- generator должен детерминированно перегенерировать: порядок/ключи — из
  шаблона; enabled по дефолту true.
