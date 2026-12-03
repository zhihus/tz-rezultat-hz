# -*- coding: utf-8 -*-
"""Red tests progress-hooks (process-flow, 2026-11-23).

1) гейты (check_map / check_questions / lint_draft / final_gate) с
   --progress <путь> ДОБАВЛЯЮТ запись {step, gate, verdict, artifacts[]}
   в прогресс.json при PASS (append-only, пишет только скрипт);
2) final_gate кросс-чек: заявленный сделанным шаг без записи гейта → FAIL.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
sys.path.insert(0, S)

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


NS = 'xmlns="http://v8.1c.ru/8.3/MDClasses"'


def rec_steps(path):
    if not os.path.exists(path):
        return []
    return [r.get("step") for r in
            json.load(open(path, encoding="utf-8")).get("records") or []]


# --- хук check_map (--progress) -------------------------------------------
tmp = tempfile.mkdtemp(prefix="hooks-")
prog = os.path.join(tmp, "прогресс.json")
cfe = os.path.join(tmp, "cfe")
os.makedirs(os.path.join(cfe, "Documents"), exist_ok=True)
open(os.path.join(cfe, "Documents", "рткТест.xml"), "w", encoding="utf-8").write(
    f"<?xml version='1.0'?>\n<MetaDataObject {NS}><Document {NS}><Properties>"
    f"<ObjectBelonging>Owned</ObjectBelonging><Name>рткТест</Name></Properties>"
    f"</Document></MetaDataObject>")
spec5 = os.path.join(tmp, "spec.json")
json.dump({"meta": {"doc_code": "ФР.X", "naming": None}}, open(spec5, "w", encoding="utf-8"))
m6 = os.path.join(tmp, "obj-map.json")
json.dump({"doc_code": "ФР.X", "objects": [
    {"id": "рткНовоеАРМ", "kind": "Обработка", "status": "новый",
     "synonym": "Новое АРМ", "attrs": []}],
    "forms": [], "backend": [], "roles": [], "deps": [], "decisions": []},
    open(m6, "w", encoding="utf-8"))
p = subprocess.run([sys.executable, "-I", os.path.join(S, "check_map.py"), m6,
                    "--spec", spec5, "--config", f"ext={cfe}",
                    "--progress", prog],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
run("check-map-record", p.returncode == 0 and "6" in rec_steps(prog))

# --- хук check_questions (--progress, exit 0) ------------------------------
led = os.path.join(tmp, "вопросы_ответы_ФР.X.md")
open(led, "w", encoding="utf-8").write(
    "# Журнал\n\nВопрос 1 [USER-ONLY]: Как назвать кнопку? Ответ: пусть «Упаковка».\n"
    "Источник: пользователь.\n")
specq = os.path.join(tmp, "specq.json")
json.dump({"meta": {"doc_code": "ФР.X"}}, open(specq, "w", encoding="utf-8"))
pq = subprocess.run([sys.executable, "-I", os.path.join(S, "check_questions.py"),
                     led, "--spec", specq, "--progress", prog],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
run("check-questions-record", pq.returncode == 0 and "2" in rec_steps(prog))

# --- хук lint_draft (--progress, чисто) ------------------------------------
import lint_draft  # noqa: E402
draft = os.path.join(tmp, "draft.md")
open(draft, "w", encoding="utf-8").write("# Раздел\n\nОбычный текст описания.\n")
sp = os.path.join(tmp, "specl.json")
json.dump({"meta": {"doc_type": "бизнес-ТЗ"}}, open(sp, "w", encoding="utf-8"))
viol = lint_draft.lint(draft, sp, "", progress=prog)
run("lint-record-clean", not viol and "7" in rec_steps(prog))

# --- хуки tz_tool (extract → шаг 4, build → шаг 5, run → оба) --------------
import tz_tool  # noqa: E402
from argparse import Namespace  # noqa: E402
_tz_dispatch = tz_tool._dispatch
tz_tool._dispatch = lambda name, argv: None
os.makedirs(os.path.join(tmp, "projects"), exist_ok=True)  # для _work_root_from
try:
    tz_tool.cmd_extract(Namespace(
        folder=None, sample="s.docx", out=os.path.join(tmp, "spec2.json"),
        elements=None, specimen=None, pii=None, catalog=None,
        progress=prog))
    tz_tool.cmd_build(Namespace(
        spec=os.path.join(tmp, "spec2.json"),
        out=os.path.join(tmp, "tpl.docx"), pii=None, progress=prog))
    tz_tool.cmd_run(Namespace(
        folder=None, sample="s.docx", out=os.path.join(tmp, "runout"),
        elements=None, specimen=None, pii=None, catalog=None))
finally:
    tz_tool._dispatch = _tz_dispatch
run("tztool-extract-record-4", "4" in rec_steps(prog))
run("tztool-build-record-5", "5" in rec_steps(prog))
run("tztool-run-auto-records-4-5",
    rec_steps(prog).count("4") >= 2 and rec_steps(prog).count("5") >= 2)

# --- final_gate кросс-чек ---------------------------------------------------
import final_gate  # noqa: E402
# шаг 7 заявлен в --progress-списке, но записи в файле нет → FAIL
prog2 = os.path.join(tmp, "прогресс2.json")
json.dump({"records": [{"step": "6", "gate": "check_map", "verdict": "PASS",
                        "artifacts": [m6]}]},
          open(prog2, "w", encoding="utf-8"), ensure_ascii=False)
problems = final_gate.check_progress_records(["1", "2", "6", "7"], prog2)
run("final-gate-crosscheck-missing", any("7" in x for x in problems))
# все заявленные шаги имеют записи → PASS
problems2 = final_gate.check_progress_records(["6"], prog2)
run("final-gate-crosscheck-ok", not problems2)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
