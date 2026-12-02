# -*- coding: utf-8 -*-
"""Red tests check_progress.py (process-flow, 2026-11-23).

прогресс.json пишут ТОЛЬКО скрипты-гейты; check_progress.py сверяет
записи с файлами на диске и печатает (по-русски) «что сделано +
первый незакрытый шаг + чего не хватает». Exit 1 — вход следующего
шага не выполнен, 0 — процесс завершён. Расхождение (запись говорит
«готово», файла на диске нет) — тоже незакрытая позиция.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def run_check(work):
    cmd = [sys.executable, "-I", os.path.join(S, "check_progress.py"),
           "--work", work]
    p = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out


def make_work(**artifacts):
    """tmp-рабочая папка: settings.yaml + артефакты по относительным путям."""
    tmp = tempfile.mkdtemp(prefix="prog-")
    open(os.path.join(tmp, "settings.yaml"), "w", encoding="utf-8").write(
        "verify_report: off\n")
    for rel, content in artifacts.items():
        path = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(content)
    return tmp


def add_records(work, records):
    path = os.path.join(work, "прогресс.json")
    json.dump({"records": records},
              open(path, "w", encoding="utf-8"), ensure_ascii=False)


# 1) нет прогресс.json → exit 1, первый незакрытый шаг — 1
tmp = make_work()
rc, out = run_check(tmp)
run("absent-progress-exit1-first-step", rc == 1 and "шаг" in out.lower())

# 2) шаги 1–2 закрыты (записи + файлы на диске) → следующий шаг 3
tmp = make_work(**{
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "вопросы_ответы_ФР.X.md"): "x",
    os.path.join("projects", "Ромашка", "проект.yaml"): "doc_type: техническое ТЗ\n",
})
add_records(tmp, [
    {"step": "1", "gate": "preflight", "verdict": "PASS", "artifacts": [
        os.path.join(tmp, "settings.yaml")]},
    {"step": "2", "gate": "check_questions", "verdict": "PASS", "artifacts": [
        os.path.join(tmp, "projects", "Ромашка", "версии", "ФР.X",
                     "вопросы_ответы_ФР.X.md")]},
])
rc, out = run_check(tmp)
run("steps12-done-next-is-3", rc == 1 and "шаг 3" in out.lower())

# 3) запись «готово», а файла на диске нет → расхождение, exit 1
tmp = make_work()
add_records(tmp, [
    {"step": "1", "gate": "preflight", "verdict": "PASS", "artifacts": [
        os.path.join(tmp, "settings.yaml")]},
    {"step": "2", "gate": "check_questions", "verdict": "PASS", "artifacts": [
        os.path.join(tmp, "missing", "вопросы_ответы.md")]},
])
rc, out = run_check(tmp)
run("stale-record-mismatch", rc == 1 and "расхождение" in out.lower())

# 4) все шаги закрыты → exit 0
tmp = make_work(**{
    os.path.join("projects", "Ромашка", "проект.yaml"): "doc_type: техническое ТЗ\n",
    os.path.join("projects", "Ромашка", "references"): "",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "вопросы_ответы_ФР.X.md"): "x",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1", "spec.json"): "{}",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1", "шаблон_ТЗ_1С.docx"): "x",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1", "obj-map.json"): "{}",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1", "draft.md"): "x",
    os.path.join("projects", "Ромашка", "тз", "ФР.X", "результат.docx"): "x",
})
recs = [{"step": str(n), "gate": f"g{n}", "verdict": "PASS",
         "artifacts": [os.path.join(tmp, "settings.yaml") if n == 1 else
                       os.path.join(tmp, "projects", "Ромашка",
                                    "версии", "ФР.X", "версия-1", "spec.json")]}
        for n in range(1, 9)]
add_records(tmp, recs)
rc, out = run_check(tmp)
run("all-done-exit0", rc == 0)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
