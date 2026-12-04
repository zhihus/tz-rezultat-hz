# Design

## Decisions

1. **Template = flat YAML** (`references/deps.template.ru.yaml`): первый
   комментарий — английская шапка из двух слов; далее — 5 секций
   (skills/runtime/unica/rendering/tools) со строками. Смешанный вид строк
   (строка со двоеточием, как «pinned packages: …») нормализуется при загрузке
   через `_norm_item` (str → str; dict → «key: value»).

2. **Shipped file = generated artifact** (`references/deps.yaml`): список
   записей `{name, severity, status, path, phase, enabled}`. Gen_deps.py читает
   шаблон и пишет файл; Preflight проверяет РОВНО этот файл (не per-project
   экземпляр). Архитектурная модель per-project instance отменяется.

3. **check_deps в preflight.py рядом с check_skills** — тот же плоский отчёт
   [OK]/[WARN]/[FAIL], та же дисциплина «_line печатает сразу». Отсутствующий
   shipped-файл — [FAIL] + ДЕЙСТВИЕ (файл обязателен).

4. **Phased records**: фазы A/B в каждой строке. Phase B в Phase A → `[DEFERRED]`
   (никогда не PASS/FAIL/SKIP); отложенная проверка никогда не считается done;
   без Phase B переход к анализу запрещён.

5. **Архитектура**: шаблон правится только в продуктовой копии скилла и коммитится;
   shipped-файл генерируется и коммитится; per-project экземпляр не вводится.

## Risks
- Строка «pinned packages: …» в YAML без кавычек парсится как
  {pinned packages: …} — нормализуем при загрузке шаблона.
- Shipped-файл может быть устаревшим относительно шаблона — version-consistency
  проверяет имена/порядок/фазы по шаблону (в том числе фиктивный мигр).
