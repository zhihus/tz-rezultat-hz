# Tasks

TEST FIRST: красный тест → фикс → зелёный; зеркала + sync_check на каждый коммит.

## 1. Regression-тесты (тест-первым)

- [ ] 1.1 Красный тест `test_unica_initial_setup.py` (если нет — создать): маркеры 11 стадий (обновление плагина → Phase A → unica.view → v8project.yaml → Git/политики → сессия → unica.search → ожидание/контроль → unica.check всех страниц → контрольное чтение → DESCRIPTION GATE); два режима (первоначальная/обычный запуск); Phase A без v8project.yaml; Phase B обязательна.
- [ ] 1.2 Красный тест `test_unica_warmup_verdict.py` (расширить): пустой/неполный контрольный поиск ≠ готово; `unica.check` все страницы; `ok:true` при failed/NotRun ≠ успех; `ready` vs `repositoryReady`.
- [ ] 1.3 Красный тест `test_find_config_split.py` (если нет — создать): регистрация в projects.yaml сохраняется; генерация v8project.yaml запрещена до unica.view; exit 42 не безусловный; локальное сканирование не доказательство.
- [ ] 1.4 Красный тест `test_deps_phase.py` (если нет — создать): записи маркируются фазой A/B; Phase A не блокируется отсутствием v8project.yaml; обязательная запись нельзя отключить через enabled:false (FAIL); отложенная проверка — явный статус и исполняется на своей фазе.
- [ ] 1.5 Красный тест возобновления (`test_progress_resume.py`, если нет — создать): check_progress первым в новой сессии; подтверждение сессии/индекса текущим вызовом; готовность индекса не записывается в прогресс.json.
- [ ] 1.6 Тесты проходят (зелёные) после правок кода/конфигурации.

## 2. Разделение find_config.py

- [ ] 2.1 Регистрацию связки конфигурации→проекта в projects.yaml сохранить; существующие данные/логику выбора проекта не потерять.
- [ ] 2.2 Исключить генерацию v8project.yaml до unica.view; пути/source sets/форматы — только из фактического результата Unica.
- [ ] 2.3 Не использовать локальный поиск файлов как доказательство обнаружения.
- [ ] 2.4 Согласовать exit 42: не безусловный (перезапуск только при реальных изменениях).
- [ ] 2.5 Определить контракт необходимости новой MCP-сессии после изменения файла.

## 3. Двухфазный Preflight

- [ ] 3.1 Phase A: плагин/версия/runtime/компоненты/MCP-связь/активная сессия (без v8project.yaml и без Git).
- [ ] 3.2 Phase B: проверка созданного v8project.yaml и Git-политик после unica.view.
- [ ] 3.3 Отложенная Phase B — явный статус, исполняется на своей фазе; обязательные записи не маскируются enabled:false/SKIP/фиктивный PASS.
- [ ] 3.4 Проверить, что существующие не-Unica проверки Preflight не меняются по смыслу.
- [ ] 3.5 test_preflight_order.py / test_preflight_unica_mcp.py / test_preflight_unica_index.py — зелёные.

## 4. Фазовая проверка deps

- [ ] 4.1 deps.template.ru.yaml + deps.yaml: маркировка записей фазой (A/B); gen_deps.py — проброс фазы.
- [ ] 4.2 check_deps: фаза A не блокируется отсутствием v8project.yaml; фаза B проверяет наличие и корректность; отложенная запись — явный статус.
- [ ] 4.3 test_deps_walk.py / test_preflight_deps.py — зелёные.

## 5. Контракт создания/проверки v8project.yaml

- [ ] 5.1 Создание/исправление по фактическим данным unica.view (пути относительные, без .., без внешних абсолютных путей, без обхода через symlink/reparse point).
- [ ] 5.2 Машинно-зависимые параметры — только в v8project.local.yaml; source sets/форматы — только в v8project.yaml.
- [ ] 5.3 Существующий файл — не перезаписывать без проверки назначения и последствий; показать назначения до изменения.

## 6. Git-подготовка

- [ ] 6.1 git init только в подтверждённом корне; запрет вложенного/родительского репозитория.
- [ ] 6.2 .gitignore точечно; .gitattributes без binary для текстовых ресурсов; индекс — .gitignore/.gitattributes/v8project.yaml (не local.yaml и не вся выгрузка).
- [ ] 6.3 EOL-нормализация (git add --renormalize) — точечная, для затронутых текстовых файлов.
- [ ] 6.4 repositoryReady — явное требование; symlink/reparse-point обход за пределы workspace — блокировка.

## 7. Ожидание и контроль индекса

- [ ] 7.1 Контракт ожидания: native MCP Tasks / unica.task.get|result (≤ 7000 мс) / unica.task.cancel; тот же taskId после разрыва; без повторного запуска исходного вызова.
- [ ] 7.2 dependencyPending/indexing — повтор того же запроса с локальной паузой (не интервал Unica); work.status=working + retryAfterMs — отдельный механизм; provider_absent → передача пользователю.
- [ ] 7.3 Контрольный поиск — по заведомо существующему объекту (из unica.view, role symbol); пустой результат ≠ готово.
- [ ] 7.4 unica.check — все страницы до page.stoppedBy: complete; ready vs repositoryReady; ok:true при failed/NotRun/незавершённом Task ≠ успех.

## 8. Новая/возобновлённая сессия

- [ ] 8.1 Проверка сессии после изменения v8project.yaml — по фактическому контракту Unica; полный перезапуск Harness не безусловен.
- [ ] 8.2 После реального обновления плагина — свежая задача ZCode + однократный unica.run (словарь операций).
- [ ] 8.3 Resume: check_progress первым; подтверждение Phase A и RAM-индекса живой сессии; не повторять первоначальную подготовку при неизменённых артефактах.
- [ ] 8.4 test_unica_session_check.py / test_preflight_restart.py / test_find_config_restart.py — зелёные.

## 9. Документация и обновление затронутых файлов

- [ ] 9.1 SKILL.md / step-protocol.ru.md / process.md / unica-setup.ru.md / process-ru.md — новые 11 стадий, два режима, Phase A/B, контракты ожидания, критерии готовности, запреты.
- [ ] 9.2 Зеркала конвейер/ + установленный скилл в том же коммите; sync_check.py → «чисто».
- [ ] 9.3 Обновить unica-setup.ru.md: «Initial setup» — 11 стадий; контракт find_config и exit codes; машинно-зависимые параметры в local.yaml.

## 10. Регрессия, валидация, коммит

- [ ] 10.1 Полный regression: portable/python/python.exe tests/run_all.py.
- [ ] 10.2 openspec validate --strict для каждого изменённого change.
- [ ] 10.3 Зеркала + sync_check; коммит(ы) + push в рабочую ветку.

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
