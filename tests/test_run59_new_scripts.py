# -*- coding: utf-8 -*-
"""Тесты GROUP 3 (run-59-fixes): новые узкие скрипты.

Два элемента:
1) diff_description.py <old.md> <new.md> — печатает ТОЛЬКО изменённые
   фрагменты (difflib), заголовок «Изменённые фрагменты:», exit 0 всегда
   (даже при отсутствии изменений). Используется после первой приёмки
   описания, чтобы публиковать дифф вместо повторной вставки всего текста.
2) preflight path guard — _check_unica_v8project: cf/cfe резолвятся в
   абсолютные, проверяются на существование, при валидности печатают
   готовую к копированию строку «--config ext=<abs> --config main=<abs>»;
   отсутствующий путь → явный FAIL ДО гейтов.

Негативы (до фикса) первыми: diff_description.py не существует;
preflight не печатает готовую --config строку.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
DIFF_DESC = os.path.join(SC, "diff_description.py")
PREFLIGHT = os.path.join(SC, "preflight.py")
# временные каталоги — в стабильной temp/ проекта (системный temp чистится
# фоновым процессом и гонится с mkdtemp)
TEMP_ROOT = os.path.join(ROOT, "temp")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def mktemp(prefix):
    # фиксированный каталог (без случайного суффикса): свежая папка из
    # mkdtemp иногда недоступна на запись в момент создания (гонка с
    # антивирусом/синхронизацией) — переиспользуемая папка этого не даёт
    d = os.path.join(TEMP_ROOT, prefix)
    os.makedirs(d, exist_ok=True)
    return d


def run_script(script, *args):
    """Запускает скрипт portable Python'ом в изолированном режиме."""
    p = subprocess.run([sys.executable, "-I", script] + list(args),
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def write(path, text):
    import time
    for _ in range(10):
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            return
        except (FileNotFoundError, OSError):
            time.sleep(0.2)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


# ============================================================
# 1) diff_description.py <old.md> <new.md>
# ============================================================
tmp = mktemp("run59-diff-")
old_p = os.path.join(tmp, "old.md")
new_p = os.path.join(tmp, "new.md")
write(old_p, "Строка общая.\nСтрока изменена старая.\nСтрока общая 2.\n")
write(new_p, "Строка общая.\nСтрока изменена новая.\nСтрока общая 2.\n")

rc, out = run_script(DIFF_DESC, old_p, new_p)
run("dd-exit0", rc == 0)
run("dd-header", "Изменённые фрагменты:" in out)
run("dd-changed-printed", "Строка изменена новая." in out)
run("dd-unchanged-hidden", "Строка общая." not in out
    and "Строка общая 2." not in out)

# идентичные файлы → exit 0, изменённых фрагментов нет
same_p = os.path.join(tmp, "same.md")
write(same_p, "Строка общая.\nСтрока изменена новая.\nСтрока общая 2.\n")
rc, out = run_script(DIFF_DESC, new_p, same_p)
run("dd-identical-exit0", rc == 0)
run("dd-identical-no-fragments", "Строка изменена новая." not in out
    and "Строка общая." not in out)

# ============================================================
# 2) preflight path guard — _check_unica_v8project
# ============================================================
sys.path.insert(0, SC)
import preflight  # noqa: E402

# валидные пути: cf/cfe существуют → готовая строка --config ext/main
work = mktemp("run59-preflight-")
main_dir = os.path.join(work, "cf")
ext_dir = os.path.join(work, "cfe")
os.makedirs(main_dir, exist_ok=True)
os.makedirs(ext_dir, exist_ok=True)
write(os.path.join(work, "v8project.yaml"),
      "workPath: 'build'\nformat: DESIGNER\nsource-set:\n"
      "  - name: main\n    type: CONFIGURATION\n"
      "    path: '%s'\n"
      "  - name: cfe\n    type: EXTENSION\n"
      "    path: '%s'\n" % (main_dir.replace(os.sep, "/"),
                            ext_dir.replace(os.sep, "/")))
lines = preflight._check_unica_v8project(work)
text = "\n".join(lines).replace("\\", "/")
run("pf-valid-config-line", "--config ext=%s" % ext_dir.replace(os.sep, "/") in text
    and "--config main=%s" % main_dir.replace(os.sep, "/") in text)
run("pf-valid-no-fail", "FAIL" not in text)

# отсутствующий путь → явный FAIL
work2 = mktemp("run59-preflight-miss-")
main2 = os.path.join(work2, "cf")
os.makedirs(main2, exist_ok=True)
write(os.path.join(work2, "v8project.yaml"),
      "workPath: 'build'\nformat: DESIGNER\nsource-set:\n"
      "  - name: main\n    type: CONFIGURATION\n"
      "    path: '%s'\n"
      "  - name: cfe\n    type: EXTENSION\n"
      "    path: '%s'\n" % (main2.replace(os.sep, "/"),
                            os.path.join(work2, "cfe-нет").replace(os.sep, "/")))
lines2 = preflight._check_unica_v8project(work2)
text2 = "\n".join(lines2)
run("pf-missing-fail", "FAIL" in text2 and "не существует" in text2)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)