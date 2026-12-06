# -*- coding: utf-8 -*-
"""check_layout.py — дисциплина файлов проекта (урок 2026-11-19).

Проверяет раскладку ВСЕХ проектов рабочей папки. В repair mode исправимое
делает САМ: переносит старые версии, возвращает более новый DOCX из архива,
перемещает чужие корневые записи и создаёт отсутствующие корневые папки.
В read_only=True ничего не меняет: все требующие исправления состояния — FAIL.
Неисправимое (незнакомые файлы в тз/) — FAIL + ДЕЙСТВИЕ, модель выполняет.
Модель НЕ раскладывает файлы руками — только запускает и делает предписания.

Раскладка-эталон:
  <проект>/references|profiles|версии|тз/
  тз/<КОД>/           — текущий итог (max V) + шаблон_ТЗ_1С.docx, ничего больше
  версии/<КОД>/версия-N/ — кухня (draft/spec/obj-map/plan/figs/miniprofiles/temp)

Вызов: python check_layout.py --work <рабочая папка>   (или --project <путь>); Preflight вызывает check_project(..., read_only=True).
"""

import argparse
import os
import re
import shutil
import sys

KOOD_RE = re.compile(r"^(?:Приложение к ТЗ |.+?_ТЗ_)(.+?)_V(\d+)")
KITCHEN = {"draft.md", "figs.json", "obj-map.json", "plan.json", "plan.md",
           "spec.json", "spec_synonyms.json", "miniprofiles.md", "oneshots",
           "шаблон_ТЗ_1С.docx",  # Б10-5.4: шаблон живёт в кухне версии
           "overrides.json",     # Б9: решения рядом со spec.json
           "исследование.md"}    # методология аналитика: фаза исследования Шага 2
# Б-T3b: spec_synonyms.json лежит рядом со spec.json; описание доработки —
# файл версии-1 (T3/T3a), оба не итог, а штатные кухонные файлы.
KITCHEN_RE = re.compile(r"^описание_доработки.*\.md$", re.IGNORECASE)
ROOT_DIRS = {"references", "profiles", "версии", "тз"}
OUT = []


def _line(tag, where, msg):
    OUT.append(f"[{tag:9}] {where}: {msg}")


def _move(src, dst_dir):
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, os.path.basename(src))
    if os.path.exists(dst):
        return None  # дубль — не перезаписывать
    shutil.move(src, dst)
    return dst


def check_tz_dir(tz, vroot, name, read_only=False):
    """тз/<КОД>: старые версии → кухня, текущая остаётся; чужое — FAIL."""
    files = os.listdir(tz)
    itogi = {}  # v -> filename
    for f in files:
        p = os.path.join(tz, f)
        m = KOOD_RE.match(f)
        if m and os.path.isfile(p):
            itogi[int(m.group(2))] = f
        elif f == "шаблон_ТЗ_1С.docx":
            continue
        elif os.path.isdir(p):
            # D3 (прогон -59): точный путь + честное предписание — скрипт
            # не переносит неизвестное сам
            _line("FAIL", name, f"{os.path.abspath(p)} — папка внутри тз; "
                                f"документы лежат плоско; ДЕЙСТВИЕ: перенеси "
                                f"вручную содержимое в версии/ или temp/")
        else:
            _line("FAIL", name, f"{os.path.abspath(p)} — не итог по шаблону "
                                f"имени и не шаблон; ДЕЙСТВИЕ: перенеси вручную "
                                f"в версии/ или temp/")
    if not itogi:
        return
    cur = max(itogi)
    code = KOOD_RE.match(itogi[cur]).group(1)
    for v, f in sorted(itogi.items()):
        if v == cur:
            continue
        target = os.path.join(vroot, code, f"версия-{v}")
        if read_only:
            _line("FAIL", name,
                  f"тз/{f} — требуется перенос в версии/{code}/версия-{v}/ (read-only)")
        else:
            dst = _move(os.path.join(tz, f), target)
            _line("ИСПРАВЛЕНО" if dst else "WARN", name,
                  f"тз/{f} → версии/{code}/версия-{v}/" + ("" if dst else " (там уже есть — дубль)"))


def check_version_dir(vd, tz, name, rel, read_only=False):
    """версия-N: итог НОВЕЕ текущего в тз → тз; старее — остаётся архивом."""
    cur_v = max([int(m.group(2)) for f in (os.listdir(tz) if os.path.isdir(tz) else [])
                 for m in [KOOD_RE.match(f)] if m] or [0])
    for f in os.listdir(vd):
        p = os.path.join(vd, f)
        if f in KITCHEN or KITCHEN_RE.match(f) or f == "temp" or os.path.isdir(p):
            continue
        m = KOOD_RE.match(f)
        if m and f.lower().endswith(".docx"):
            if int(m.group(2)) <= cur_v:
                continue  # старая версия — архив в кухнях, в тз не переносим
            if read_only:
                _line("FAIL", name,
                      f"{rel}/{f} — требуется перенос в тз/ (read-only)")
            else:
                dst = _move(p, tz)
                _line("ИСПРАВЛЕНО" if dst else "WARN", name,
                      f"{rel}/{f} → тз/" + ("" if dst else " (в тз уже есть — дубль)"))
        else:
            _line("WARN", name, f"{rel}/{f} — не кухонный файл; проверить раскладку")


def check_project(proj, work, read_only=False):
    """Проверяет раскладку одного проекта.

    read_only=True: ничего не создаёт и не перемещает; несоответствия дают FAIL.
    Возвращает True только при нуле [FAIL]; иначе False. [OK] печатается
    ТОЛЬКО при нуле [FAIL] (PF-14) — раньше [OK] печатался всегда, даже
    после накопленных FAIL."""
    name = os.path.basename(proj)
    start = len(OUT)
    for d in sorted(ROOT_DIRS):
        root_path = os.path.join(proj, d)
        if read_only:
            if not os.path.isdir(root_path):
                _line("FAIL", name,
                      f"обязательная папка {d}/ отсутствует (read-only)")
        else:
            os.makedirs(root_path, exist_ok=True)
    # корень проекта: чужие записи → temp/<имя>/
    for entry in sorted(os.listdir(proj)):
        if entry in ROOT_DIRS:
            continue
        if read_only:
            _line("FAIL", name,
                  f"корень/{entry} — не корневая папка проекта; требуется перенос в temp/{name}/ (read-only)")
        else:
            dst = _move(os.path.join(proj, entry), os.path.join(work, "temp", name))
            _line("ИСПРАВЛЕНО" if dst else "FAIL", name,
                  f"корень/{entry} — не корневая папка проекта → temp/{name}/"
                  + ("" if dst else " (не удалось перенести)"))
    tz_root = os.path.join(proj, "тз")
    vroot = os.path.join(proj, "версии")
    for code in sorted(os.listdir(tz_root) if os.path.isdir(tz_root) else []):
        d = os.path.join(tz_root, code)
        if os.path.isdir(d):
            check_tz_dir(d, vroot, name, read_only=read_only)
    for code in sorted(os.listdir(vroot) if os.path.isdir(vroot) else []):
        vd = os.path.join(vroot, code)
        if not os.path.isdir(vd):
            continue
        for sub in sorted(os.listdir(vd)):
            if sub.startswith("версия-"):
                check_version_dir(os.path.join(vd, sub),
                                  os.path.join(tz_root, code), name,
                                  f"версии/{code}/{sub}", read_only=read_only)
            elif (sub == "temp" or sub.startswith("вопросы_ответы_")
                  or sub == "дифф_разделов.md"):
                continue  # штатные записи уровня <КОД>
            else:
                _line("WARN", name, f"версии/{code}/{sub} — не версия-N и не temp")
    lines = OUT[start:]
    bad = sum(1 for ln in lines if ln.startswith("[FAIL"))
    if not bad:
        _line("OK", name, "раскладка проверена")
        return True
    return False


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None)
    ap.add_argument("--project", default=None, help="путь к папке проекта")
    args = ap.parse_args()
    if args.project:
        check_project(args.project, os.path.dirname(args.project.rstrip("/\\")))
    else:
        projs = os.path.join(args.work, "projects")
        for name in sorted(os.listdir(projs)) if os.path.isdir(projs) else []:
            if os.path.isdir(os.path.join(projs, name)):
                check_project(os.path.join(projs, name), args.work)
    for ln in OUT:
        print(ln)
    bad = sum(1 for ln in OUT if ln.startswith("[FAIL"))
    print(f"[ИТОГ check_layout] {'FAIL ' + str(bad) + ' — выполнить ДЕЙСТВИЯ' if bad else 'чисто'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
