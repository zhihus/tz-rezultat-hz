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
    """Связка 1С: файлы .cf/.cfe, v8project*.yaml ИЛИ каталоги-выгрузки
    Designer — cf/cfe, содержащие Configuration.xml. В выгрузку не спускаемся
    (десятки тысяч файлов)."""
    hits = []
    for dirpath, dirnames, filenames in os.walk(path):
        depth = dirpath[len(path):].count(os.sep)
        if depth >= max_depth:
            dirnames[:] = []
        lows = [fn.lower() for fn in filenames]
        base = os.path.basename(dirpath).lower()
        if base in ("cf", "cfe") and "configuration.xml" in lows:
            hits.append(os.path.abspath(dirpath))
            dirnames[:] = []  # в выгрузку не спускаться
            continue
        for fn in filenames:
            low = fn.lower()
            if fn in _MARKERS or low.endswith((".cf", ".cfe")):
                hits.append(os.path.abspath(os.path.join(dirpath, fn)))
    return hits


def _derive_main_ext(hits):
    """Каталоги main (cf) и ext (cfe) из находок — каталог узнаётся по
    компоненту пути «cf»/«cfe», а не по родителю файла (inside выгрузке есть
    вложенные каталоги). Возвращает (main, ext) — абсолютные пути или None."""
    main = ext = None
    for h in hits:
        d = h if os.path.isdir(h) else os.path.dirname(h)
        parts = os.path.normpath(d).split(os.sep)
        for i, comp in enumerate(parts):
            base = comp.lower()
            if base == "cfe" or (base.endswith("cfe") and len(base) <= 6):
                if ext is None:
                    cand = os.sep.join(parts[:i + 1])
                    if os.path.isdir(cand):
                        ext = os.path.abspath(cand)
                break
            if base == "cf":
                if main is None:
                    cand = os.sep.join(parts[:i + 1])
                    if os.path.isdir(cand):
                        main = os.path.abspath(cand)
    # выгрузка расширения обычно рядом с cf: <родитель>/cfe
    if main and not ext:
        sib = os.path.join(os.path.dirname(main), "cfe")
        if os.path.isdir(sib):
            ext = os.path.abspath(sib)
    return main, ext


def _distinct_dirs(hits, kind):
    """Отдельные имена каталогов cf/cfe по всем находкам — для проверки
    однозначности (иначе автовыбор первого по порядку запрещён)."""
    seen = []
    for h in hits:
        d = h if os.path.isdir(h) else os.path.dirname(h)
        parts = os.path.normpath(d).split(os.sep)
        for i, comp in enumerate(parts):
            base = comp.lower()
            if kind == "cfe" and (base == "cfe" or (base.endswith("cfe") and len(base) <= 6)):
                cand = os.sep.join(parts[:i + 1])
                if os.path.isdir(cand) and cand not in seen:
                    seen.append(cand)
                break
            if kind == "cf" and base == "cf":
                cand = os.sep.join(parts[:i + 1])
                if os.path.isdir(cand) and cand not in seen:
                    seen.append(cand)
                break
    return seen


def _manifest_path(work):
    return next((p for p in (os.path.join(work, "projects.yaml"),
                             os.path.join(work, "projects", "projects.yaml"))
                 if os.path.exists(p)), None)


def _print_candidates(candidates):
    for i, c in enumerate(candidates):
        print("  [КАНДИДАТ] #%d %s" % (i + 1, c))


def _main_impl(args):
    # 1. Валидация входа — до любого чтения/поиска.
    if not os.path.lexists(args.path):
        print("[ИТОГ] папка не существует: %s" % args.path)
        emit_user_message("workdir_missing")
        sys.exit(EXIT_PATH_INVALID)
    if not os.path.isdir(args.path):
        print("[ИТОГ] путь не является папкой: %s" % args.path)
        sys.exit(EXIT_PATH_INVALID)
    if args.work and not os.path.isdir(args.work):
        print("[ИТОГ] рабочая папка недоступна: %s" % args.work)
        emit_user_message("workdir_missing")
        sys.exit(EXIT_PATH_INVALID)

    # 2. Обязательная зависимость.
    yaml_mod = _require_yaml("регистрация связки конфигурации→проекта")
    safe_load, safe_dump = yaml_mod.safe_load, yaml_mod.safe_dump

    # 3. Локальный поиск — только для ассоциации конфигурации с проектом.
    hits = find(args.path, args.max_depth)
    for h in hits[:20]:
        print("[НАЙДЕНО] %s" % h)
    if len(hits) > 20:
        print("[НАЙДЕНО] … всего %d файлов" % len(hits))

    if not hits:
        print("[ИТОГ] связка 1С не найдена в пути — ассоциация не может быть "
              "зарегистрирована.")
        print("[ДЕЙСТВИЕ] укажите --path к папке с конфигурацией (cf/cfe или "
              "выгрузка Designer). Поиск не подтверждает source-set discovery — "
              "это делает unica.view {}.")
        emit_user_message("config_link_missing")
        sys.exit(EXIT_AMBIGUOUS)

    # 4. Однозначность находок: несколько каталогов main/ext → выбор запрещён.
    cf_dirs = _distinct_dirs(hits, "cf")
    cfe_dirs = _distinct_dirs(hits, "cfe")
    if len(cf_dirs) > 1:
        print("[ИТОГ] найдено несколько каталогов cf — ассоциация неоднозначна.")
        _print_candidates(cf_dirs)
        print("[ДЕЙСТВИЕ] перезапустите с --path к конкретной папке (один из кандидатов); "
              "автовыбор запрещён.")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_AMBIGUOUS)
    if len(cfe_dirs) > 1:
        print("[ИТОГ] найдено несколько каталогов cfe — ассоциация неоднозначна.")
        _print_candidates(cfe_dirs)
        print("[ДЕЙСТВИЕ] перезапустите с --path к конкретной папке (один из кандидатов); "
              "автовыбор запрещён.")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_AMBIGUOUS)

    # 5. Рабочая папка и манифест проектов.
    work = args.work
    if not work:
        print("[ИТОГ] не задана рабочая папка (--work) — ассоциация не может "
              "быть зарегистрирована.")
        print("[ДЕЙСТВИЕ] перезапустите с --work <рабочая папка>.")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_AMBIGUOUS)
    manifest = _manifest_path(work)
    if not manifest:
        print("[ИТОГ] манифеста projects.yaml нет — ассоциация не зарегистрирована.")
        print("[ДЕЙСТВИЕ] сначала создайте проект (init_project), затем повторите запуск.")
        emit_user_message("config_link_missing")
        sys.exit(EXIT_AMBIGUOUS)
    try:
        with open(manifest, encoding="utf-8") as f:
            data = safe_load(f)
    except Exception as e:
        print("[ОШИБКА] манифест projects.yaml не читается: %s" % str(e)[:200])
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
    projects = [p for p in projects if isinstance(p, dict)]

    if not projects:
        print("[ИТОГ] манифест пуст — нет проектов для ассоциации.")
        print("[ДЕЙСТВИЕ] добавьте проект в projects.yaml (init_project), затем повторите запуск.")
        emit_user_message("config_link_missing")
        sys.exit(EXIT_AMBIGUOUS)

    # 6. Разрешение проекта: явный --name или единственный проект.
    if args.name:
        entry = next((p for p in projects if p.get("name") == args.name), None)
        if entry is None:
            print("[ИТОГ] проект «%s» не найден в манифесте." % args.name)
            _print_candidates([str(p.get("name") or "?") for p in projects])
            print("[ДЕЙСТВИЕ] перезапустите с --name <имя из списка>; "
                  "автовыбор запрещён.")
            emit_user_message("find_config_failed")
            sys.exit(EXIT_AMBIGUOUS)
    elif len(projects) > 1:
        print("[ИТОГ] несколько проектов в манифесте — выбор неоднозначный.")
        _print_candidates([str(p.get("name") or "?") for p in projects])
        print("[ДЕЙСТВИЕ] перезапустите с --name <имя из списка>; "
              "автовыбор запрещён.")
        emit_user_message("find_config_failed")
        sys.exit(EXIT_AMBIGUOUS)
    else:
        entry = projects[0]

    # 7. Вывод каталогов конфигурации.
    main, ext = _derive_main_ext(hits)
    if not main and not ext:
        print("[ИТОГ] не удалось вывести каталоги конфигурации из находок — "
              "ассоциация не зарегистрирована.")
        print("[ДЕЙСТВИЕ] укажите --path к папке с конфигурацией (cf/cfe или "
              "выгрузка Designer).")
        emit_user_message("config_link_missing")
        sys.exit(EXIT_AMBIGUOUS)

    # 8. Регистрация ассоциации: только projects.yaml, без побочных мутаций.
    cfg = entry.setdefault("config", {})
    changed = False
    if main and not cfg.get("main"):
        cfg["main"] = main
        changed = True
    if ext and not cfg.get("ext"):
        cfg["ext"] = ext
        changed = True

    if changed:
        with open(manifest, "w", encoding="utf-8") as f:
            safe_dump(data, f, allow_unicode=True, sort_keys=False)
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
