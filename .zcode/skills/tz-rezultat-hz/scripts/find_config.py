# -*- coding: utf-8 -*-
"""find_config.py — ассоциация конфигурации 1С ↔ проекта (Шаг 1 п.4).

Единственная роль скрипта — регистрация связки конфигурация→проект в
projects.yaml. Он НЕ создаёт и НЕ исправляет v8project.yaml (это —
стадия агента по фактическим данным unica.view {}); НЕ подтверждает
source-set discovery (это unica.view {}); НЕ управляет рестартом сессии;
exit 42 и --harness больше не существуют.

Коды возврата:
  0 — ассоциация найдена/зарегистрирована;
  1 — обязательный PyYAML отсутствует;
  2 — входной путь / рабочая папка недоступны, невалидны или не читаемы;
  3 — нет однозначной ассоциации: WARN + обязательный явный выбор проекта
      пользователем (без записи и без побочных изменений);
  4 — внутренняя ошибка с диагностикой.

Использование:
  python find_config.py --path <папка> [--max-depth 4] [--work <папка>]
                         [--name <имя проекта>]
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from user_messages import emit_user_message

EXIT_OK = 0
EXIT_DEPS_MISSING = 1   # PyYAML отсутствует (обязательная зависимость)
EXIT_PATH_INVALID = 2   # путь / рабочая папка невалидны или недоступны
EXIT_AMBIGUOUS = 3      # нет однозначной ассоциации — явный выбор обязателен
EXIT_INTERNAL = 4       # внутренняя ошибка / нечитаемый манифест

_MARKERS = ("v8project.yaml", "v8project.local.yaml")


def _require_yaml(where):
    """PyYAML — обязательная зависимость конвейера (см. requirements.txt;
    жёстко импортируется preflight/find_config). Отсутствие → понятная
    диагностика и ненулевой код, без необработанного traceback."""
    try:
        import yaml
        return yaml
    except ImportError:
        print("[FAIL] PyYAML не установлен — обязательная зависимость "
              "конвейера (%s)." % where)
        emit_user_message("find_config_failed")
        print("[ДЕЙСТВИЕ] агент: запустите Bootstrap --rebuild")
        sys.exit(EXIT_DEPS_MISSING)


def find(path, max_depth):
    """Ищет признаки конфигурации для ассоциации. Ошибки обхода не
    игнорируются: частичный поиск не может считаться успешным."""
    root = os.path.abspath(path)
    hits = []
    walk_errors = []

    def _onerror(error):
        walk_errors.append(error)

    for dirpath, dirnames, filenames in os.walk(root, onerror=_onerror):
        relative = os.path.relpath(dirpath, root)
        depth = 0 if relative == os.curdir else relative.count(os.sep) + 1
        if depth >= max_depth:
            dirnames[:] = []
        lows = {fn.lower() for fn in filenames}
        base = os.path.basename(dirpath).lower()
        if base in ("cf", "cfe") and "configuration.xml" in lows:
            hits.append(os.path.abspath(dirpath))
            dirnames[:] = []
            continue
        for fn in filenames:
            low = fn.lower()
            if low in _MARKERS or low.endswith((".cf", ".cfe")):
                hits.append(os.path.abspath(os.path.join(dirpath, fn)))

    if walk_errors:
        error = walk_errors[0]
        raise OSError("ошибка чтения каталога при поиске конфигурации: %s" % error) from error
    return hits


def _classify_hit(hit):
    """Возвращает (main|ext, каталог) для каталога выгрузки или файла."""
    is_dir = os.path.isdir(hit)
    directory = os.path.abspath(hit if is_dir else os.path.dirname(hit))
    parts = os.path.normpath(directory).split(os.sep)

    # Явные каталоги выгрузки имеют приоритет над расширением файла.
    for i, comp in enumerate(parts):
        base = comp.lower()
        if base == "cfe" or (base.endswith("cfe") and len(base) <= 6):
            return "ext", os.path.abspath(os.sep.join(parts[:i + 1]))
        if base == "cf":
            return "main", os.path.abspath(os.sep.join(parts[:i + 1]))

    if not is_dir:
        extension = os.path.splitext(hit)[1].lower()
        if extension == ".cfe":
            return "ext", directory
        if extension == ".cf":
            return "main", directory

    # v8project*.yaml и другие маркеры без явного типа сохраняют
    # прежнюю семантику: каталог-родитель относится к main.
    return "main", directory


def _distinct_dirs(hits, kind):
    """Уникальные каталоги конфигурации указанного типа."""
    seen = []
    normalized = set()
    for hit in hits:
        hit_kind, directory = _classify_hit(hit)
        key = os.path.normcase(os.path.normpath(directory))
        if hit_kind == kind and key not in normalized:
            normalized.add(key)
            seen.append(directory)
    return seen


def _derive_main_ext(hits):
    """Каталоги main/ext из однозначных находок."""
    main_dirs = _distinct_dirs(hits, "main")
    ext_dirs = _distinct_dirs(hits, "ext")
    main = main_dirs[0] if main_dirs else None
    ext = ext_dirs[0] if ext_dirs else None

    # Выгрузка расширения обычно находится рядом с main: <parent>/cfe.
    if main and not ext:
        sibling = os.path.join(os.path.dirname(main), "cfe")
        if os.path.isdir(sibling):
            ext = os.path.abspath(sibling)
    return main, ext


def _manifest_path(work):
    return next((p for p in (os.path.join(work, "projects.yaml"),
                             os.path.join(work, "projects", "projects.yaml"))
                 if os.path.exists(p)), None)


def _print_candidates(candidates):
    for i, c in enumerate(candidates):
        print("  [КАНДИДАТ] #%d %s" % (i + 1, c))


def _pause_for_association():
    """Единый WARN и блокирующее сообщение для всех исходов exit 3."""
    print("[WARN] ассоциация конфигурации и проекта не определена; подготовка приостановлена.")
    emit_user_message("config_association_required")


def _main_impl(args):
    # 1. Валидация входных путей до чтения/поиска.
    if not os.path.lexists(args.path):
        print("[ИТОГ] папка конфигурации не существует: %s" % args.path)
        emit_user_message("config_path_unreadable")
        sys.exit(EXIT_PATH_INVALID)
    if not os.path.isdir(args.path):
        print("[ИТОГ] путь конфигурации не является папкой: %s" % args.path)
        emit_user_message("config_path_unreadable")
        sys.exit(EXIT_PATH_INVALID)
    if not args.work:
        print("[ИТОГ] не указана рабочая папка (--work) — ассоциация не может быть зарегистрирована.")
        print("[ДЕЙСТВИЕ] повторите запуск с --work <рабочая папка>.")
        emit_user_message("work_folder_required")
        sys.exit(EXIT_PATH_INVALID)
    if not os.path.isdir(args.work):
        print("[ИТОГ] рабочая папка недоступна: %s" % args.work)
        emit_user_message("workdir_missing")
        sys.exit(EXIT_PATH_INVALID)

    # 2. Обязательная зависимость.
    yaml_mod = _require_yaml("регистрация связки конфигурации→проекта")
    safe_load, safe_dump = yaml_mod.safe_load, yaml_mod.safe_dump

    # 3. Локальный поиск используется только для ассоциации.
    try:
        hits = find(args.path, args.max_depth)
    except OSError as e:
        print("[ИТОГ] не удалось полностью прочитать папку конфигурации: %s" % str(e)[:200])
        emit_user_message("config_path_unreadable")
        sys.exit(EXIT_PATH_INVALID)

    for hit in hits[:20]:
        print("[НАЙДЕНО] %s" % hit)
    if len(hits) > 20:
        print("[НАЙДЕНО] … всего %d файлов" % len(hits))

    if not hits:
        print("[ИТОГ] признаки конфигурации 1С не найдены — ассоциация не зарегистрирована.")
        print("[ДЕЙСТВИЕ] уточните путь к конфигурации; локальный поиск не заменяет unica.view {}.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)

    # 4. Неоднозначные каталоги конфигурации нельзя выбирать автоматически.
    main_dirs = _distinct_dirs(hits, "main")
    ext_dirs = _distinct_dirs(hits, "ext")
    if len(main_dirs) > 1:
        print("[ИТОГ] найдено несколько каталогов основной конфигурации — ассоциация неоднозначна.")
        _print_candidates(main_dirs)
        print("[ДЕЙСТВИЕ] уточните путь к единственной основной конфигурации.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)
    if len(ext_dirs) > 1:
        print("[ИТОГ] найдено несколько каталогов расширения — ассоциация неоднозначна.")
        _print_candidates(ext_dirs)
        print("[ДЕЙСТВИЕ] уточните путь к единственному каталогу расширения.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)

    # 5. Манифест проекта.
    manifest = _manifest_path(args.work)
    if not manifest:
        print("[ИТОГ] манифест projects.yaml отсутствует — ассоциация не зарегистрирована.")
        print("[ДЕЙСТВИЕ] сначала создайте проект через init_project.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)

    try:
        with open(manifest, encoding="utf-8") as stream:
            data = safe_load(stream)
    except OSError as e:
        print("[ИТОГ] манифест projects.yaml недоступен для чтения: %s" % str(e)[:200])
        emit_user_message("config_path_unreadable")
        sys.exit(EXIT_PATH_INVALID)
    except Exception as e:
        print("[ОШИБКА] манифест projects.yaml содержит ошибку: %s" % str(e)[:200])
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)

    if data is None:
        data = {}
    if not isinstance(data, dict):
        print("[ОШИБКА] projects.yaml: манифест должен быть словарём (ключ projects)")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)

    projects = data.get("projects")
    if projects is None:
        projects = []
    if not isinstance(projects, list):
        print("[ОШИБКА] projects.yaml: «projects» должен быть списком записей")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)

    invalid_records = [
        i + 1 for i, project in enumerate(projects)
        if not isinstance(project, dict)
    ]
    if invalid_records:
        print("[ОШИБКА] projects.yaml: записи проектов должны быть словарями; "
              "некорректные позиции: %s" % ", ".join(map(str, invalid_records)))
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)

    invalid_names = [
        i + 1 for i, project in enumerate(projects)
        if not isinstance(project.get("name"), str) or not project.get("name").strip()
    ]
    if invalid_names:
        print("[ОШИБКА] projects.yaml: у каждой записи должно быть непустое строковое поле name; "
              "некорректные позиции: %s" % ", ".join(map(str, invalid_names)))
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)

    if not projects:
        print("[ИТОГ] манифест пуст — нет проектов для ассоциации.")
        print("[ДЕЙСТВИЕ] добавьте проект в projects.yaml через init_project.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)

    # 6. Выбор только единственного или явно указанного проекта.
    if args.name:
        matches = [project for project in projects if project.get("name") == args.name]
        if not matches:
            print("[ИТОГ] проект «%s» не найден в манифесте." % args.name)
            _print_candidates([project["name"] for project in projects])
            print("[ДЕЙСТВИЕ] укажите существующее уникальное имя через --name.")
            _pause_for_association()
            sys.exit(EXIT_AMBIGUOUS)
        if len(matches) > 1:
            print("[ИТОГ] имя проекта «%s» встречается несколько раз — выбор неоднозначен." % args.name)
            _print_candidates([project["name"] for project in matches])
            print("[ДЕЙСТВИЕ] исправьте дублирующиеся имена в projects.yaml; автовыбор запрещён.")
            _pause_for_association()
            sys.exit(EXIT_AMBIGUOUS)
        entry = matches[0]
    elif len(projects) > 1:
        print("[ИТОГ] несколько проектов в манифесте — выбор неоднозначный.")
        _print_candidates([project["name"] for project in projects])
        print("[ДЕЙСТВИЕ] перезапустите с --name <имя из списка>; автовыбор запрещён.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)
    else:
        entry = projects[0]

    # 7. Каталоги конфигурации. Неоднозначность уже проверена выше.
    main, ext = _derive_main_ext(hits)
    if not main and not ext:
        print("[ИТОГ] не удалось вывести каталоги конфигурации из находок — ассоциация не зарегистрирована.")
        print("[ДЕЙСТВИЕ] уточните путь к конфигурации.")
        _pause_for_association()
        sys.exit(EXIT_AMBIGUOUS)

    # 8. Единственная разрешённая мутация — projects.yaml.
    cfg = entry.get("config")
    if cfg is None:
        cfg = {}
    elif not isinstance(cfg, dict):
        print("[ОШИБКА] projects.yaml: поле config проекта должно быть словарём")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)

    changed = False
    if main and not cfg.get("main"):
        cfg["main"] = main
        changed = True
    if ext and not cfg.get("ext"):
        cfg["ext"] = ext
        changed = True

    if changed:
        entry["config"] = cfg
        try:
            with open(manifest, "w", encoding="utf-8") as stream:
                safe_dump(data, stream, allow_unicode=True, sort_keys=False)
        except OSError as e:
            print("[ИТОГ] не удалось записать projects.yaml: %s" % str(e)[:200])
            emit_user_message("workdir_not_writable")
            sys.exit(EXIT_PATH_INVALID)
        print("[ФИКСАЦИЯ] связка зарегистрирована в %s "
              "(проект «%s»): main=%s, ext=%s"
              % (manifest, entry.get("name"), cfg.get("main"), cfg.get("ext")))
    else:
        print("[ФИКСАЦИЯ] связка уже актуальна в %s (проект «%s») — не переписываю."
              % (manifest, entry.get("name")))
    sys.exit(EXIT_OK)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="find_config — ассоциация конфигурации 1С ↔ проекта (projects.yaml)")
    ap.add_argument("--path", required=True,
                    help="папка с конфигурацией (cf/cfe или выгрузка Designer)")
    ap.add_argument("--max-depth", type=int, default=4)
    ap.add_argument("--work", default=None,
                    help="рабочая папка с projects.yaml — найденная связка "
                         "ЗАФИКСИРУЕТСЯ в манифесте (E-56)")
    ap.add_argument("--name", default=None,
                    help="имя проекта в манифесте; по умолчанию — единственный проект")
    args = ap.parse_args()

    try:
        _main_impl(args)
    except SystemExit:
        raise
    except Exception as e:
        print("[ОШИБКА] внутренняя ошибка: %s" % str(e)[:200])
        emit_user_message("find_config_failed")
        sys.exit(EXIT_INTERNAL)


if __name__ == "__main__":
    main()
