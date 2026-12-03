# T1 — задачи

1. [x] Падающий тест `tests/test_extract_sole_table.py`:
   негатив (0 таблиц → пусто), позитив (1 таблица в 1 из N →
   `sole_source: true`, `source_file`).
2. [x] `extract_spec.py` (`intersect_specs`): порог `n>=1`,
   `sole_source`, `source_file`.
3. [x] Падающий/зелёный тест рендера: `build_from_spec.py` ставит
   миноритарную таблицу в шаблон.
4. [x] Полный suite `tests/run_tests.py` — зелёный.
5. [x] Прогоны `tz_tool.py run`: business (PASS 15/15),
   tech (`variations.tables >= 1` от «-10»).
6. [x] sync_check «чисто» + зеркало ~/.agents + конвейер/.
7. [x] Коммит `feat(extract): T1 minority tables ...`,
   `openspec archive t1-minority-tables`.
