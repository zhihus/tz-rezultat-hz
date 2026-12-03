# -*- coding: utf-8 -*-
"""Regression tests for check_progress.py.

Step 1 requires settings.yaml and the live-session Unica confirmation is
handled by the agent. The project manifest and references belong to Step 3.
Each pattern listed for a step is a required artifact group.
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
    tmp = tempfile.mkdtemp(prefix="prog-")
    open(os.path.join(tmp, "settings.yaml"), "w", encoding="utf-8").write(
        "settings:\n  verify_report: off\n")
    for rel, content in artifacts.items():
        path = os.path.join(tmp, rel)
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        if os.path.basename(rel) == "references":
            os.makedirs(path, exist_ok=True)
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
    return tmp


def add_records(work, records):
    path = os.path.join(work, "прогресс.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"records": records}, fh, ensure_ascii=False)


def rec(step, gate, *artifacts):
    return {"step": str(step), "gate": gate, "verdict": "PASS",
            "artifacts": list(artifacts)}


# 1) no progress state: the first unfinished item is Step 1.
tmp = make_work()
rc, out = run_check(tmp)
run("absent-progress-exit1-first-step", rc == 1 and "шаг 1" in out.lower())


# 2) Step 1 and Step 2 are complete on a new project with NO project manifest.
#    The first unfinished step must be Step 3, where init_project creates it.
tmp = make_work(**{
    os.path.join("projects", "Ромашка", "версии", "ФР.X",
                 "вопросы_ответы_ФР.X.md"): "x",
})
add_records(tmp, [
    rec(1, "preflight", os.path.join(tmp, "settings.yaml")),
    rec(2, "check_questions", os.path.join(
        tmp, "projects", "Ромашка", "версии", "ФР.X",
        "вопросы_ответы_ФР.X.md")),
])
rc, out = run_check(tmp)
run("step1-does-not-require-project-manifest", rc == 1 and "шаг 3" in out.lower())
run("step3-reports-manifest-and-references",
    "projects.yaml" in out and "projects/*/references" in out)


# 3) A stray YAML file under projects/ must not substitute for settings.yaml.
tmp = tempfile.mkdtemp(prefix="prog-no-settings-")
stray = os.path.join(tmp, "projects", "stray.yaml")
os.makedirs(os.path.dirname(stray), exist_ok=True)
with open(stray, "w", encoding="utf-8") as fh:
    fh.write("doc_type: техническое ТЗ\n")
add_records(tmp, [rec(1, "preflight", stray)])
rc, out = run_check(tmp)
run("settings-required-not-stray-project-yaml",
    rc == 1 and "шаг 1" in out.lower() and "settings.yaml" in out)


# 4) Missing artifact referenced by a PASS record is still a mismatch.
tmp = make_work()
missing = os.path.join(tmp, "projects", "Ромашка", "версии", "ФР.X",
                       "вопросы_ответы.md")
add_records(tmp, [
    rec(1, "preflight", os.path.join(tmp, "settings.yaml")),
    rec(2, "check_questions", missing),
])
rc, out = run_check(tmp)
run("stale-record-mismatch", rc == 1 and "расхождение" in out.lower())


# 5) All technical-TZ steps complete, with both Step 3 artifact groups.
tmp = make_work(**{
    "projects.yaml": "projects:\n- name: Ромашка\n  doc_type: техническое ТЗ\n",
    os.path.join("projects", "Ромашка", "references"): "",
    os.path.join("projects", "Ромашка", "версии", "ФР.X",
                 "вопросы_ответы_ФР.X.md"): "x",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "spec.json"): "{}",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "шаблон_ТЗ_1С.docx"): "x",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "obj-map.json"): "{}",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "draft.md"): "x",
    os.path.join("projects", "Ромашка", "тз", "ФР.X",
                 "результат.docx"): "x",
})
manifest = os.path.join(tmp, "projects.yaml")
refs = os.path.join(tmp, "projects", "Ромашка", "references")
ledger = os.path.join(tmp, "projects", "Ромашка", "версии", "ФР.X",
                      "вопросы_ответы_ФР.X.md")
version = os.path.join(tmp, "projects", "Ромашка", "версии", "ФР.X", "версия-1")
recs = [
    rec(1, "preflight", os.path.join(tmp, "settings.yaml")),
    rec(2, "check_questions", ledger),
    rec(3, "init_project", manifest, refs),
    rec(4, "extract", os.path.join(version, "spec.json")),
    rec(5, "build", os.path.join(version, "шаблон_ТЗ_1С.docx")),
    rec(6, "check_map", os.path.join(version, "obj-map.json")),
    rec(7, "lint_draft", os.path.join(version, "draft.md")),
    rec(8, "final_gate", os.path.join(
        tmp, "projects", "Ромашка", "тз", "ФР.X", "результат.docx")),
]
add_records(tmp, recs)
rc, out = run_check(tmp)
run("all-technical-steps-done-exit0", rc == 0)


# 6) Business-TZ detection reads the actual root projects.yaml manifest;
#    Step 6 is skipped without requiring obj-map.json or a Step 6 record.
tmp = make_work(**{
    "projects.yaml": "projects:\n- name: Ромашка\n  doc_type: бизнес-ТЗ\n",
    os.path.join("projects", "Ромашка", "references"): "",
    os.path.join("projects", "Ромашка", "версии", "ФР.X",
                 "вопросы_ответы_ФР.X.md"): "x",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "spec.json"): "{}",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "шаблон_ТЗ_1С.docx"): "x",
    os.path.join("projects", "Ромашка", "версии", "ФР.X", "версия-1",
                 "draft.md"): "x",
    os.path.join("projects", "Ромашка", "тз", "ФР.X",
                 "результат.docx"): "x",
})
manifest = os.path.join(tmp, "projects.yaml")
refs = os.path.join(tmp, "projects", "Ромашка", "references")
ledger = os.path.join(tmp, "projects", "Ромашка", "версии", "ФР.X",
                      "вопросы_ответы_ФР.X.md")
version = os.path.join(tmp, "projects", "Ромашка", "версии", "ФР.X", "версия-1")
result = os.path.join(tmp, "projects", "Ромашка", "тз", "ФР.X", "результат.docx")
add_records(tmp, [
    rec(1, "preflight", os.path.join(tmp, "settings.yaml")),
    rec(2, "check_questions", ledger),
    rec(3, "init_project", manifest, refs),
    rec(4, "extract", os.path.join(version, "spec.json")),
    rec(5, "build", os.path.join(version, "шаблон_ТЗ_1С.docx")),
    # Step 6 intentionally has no obj-map and no progress record for business TZ.
    rec(7, "lint_draft", os.path.join(version, "draft.md")),
    rec(8, "final_gate", result),
])
rc, out = run_check(tmp)
run("business-step6-skipped-from-root-manifest", rc == 0 and
    "не требуется (бизнес-ТЗ)" in out)


fails = [name for name, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
