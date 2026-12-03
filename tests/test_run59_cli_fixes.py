# -*- coding: utf-8 -*-
"""Тест run-59 (Часть D): CLI-флаги конвейера.

Подзадачи (одним файлом, по spec pipeline-scripts):
1) final_gate --work: флаг есть; format-agent ищется ПЕРВЫМ в
   <work>/format-agent-skill, затем <work>/.zcode/skills/format-agent-skill,
   затем cwd (verify_template._find_skill_dir(work)).
2) tz_tool build --pii {sanitize,keep}: флаг есть в build и прокидывается
   в build_from_spec.
3) check_description --text "<описание>": скрипт сам создаёт файл
   описания и запускает обычный поток (реальное → 0, короткое → 42).
4) check_layout: версии/<КОД>/вопросы_ответы_<КОД>.md и дифф_разделов.md —
   штатные записи уровня <КОД> → без WARN (чужой файл на том же уровне —
   WARN, контроль).
"""
import argparse
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
sys.path.insert(0, SCRIPTS)

import tz_tool
import verify_template as vtmod

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def _run_script(script, *args):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + list(args),
                       capture_output=True)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


# ── 1) final_gate --work ────────────────────────────────────────────────
# work-копия ПЕРВЫМ: в cwd лежит другая копия — не должна перехватывать.
_w1 = tempfile.mkdtemp(prefix="run59_work_")
os.makedirs(os.path.join(_w1, "format-agent-skill"))
_cwd1 = tempfile.mkdtemp(prefix="run59_cwd_")
os.makedirs(os.path.join(_cwd1, "format-agent-skill"))
_cwd = os.getcwd()
os.chdir(_cwd1)
try:
    found = vtmod._find_skill_dir(work=_w1)
finally:
    os.chdir(_cwd)
run("work-copy-first",
    os.path.normpath(found) == os.path.normpath(os.path.join(_w1, "format-agent-skill")))

# work/.zcode/skills — второй вариант (без корневой копии)
_w2 = tempfile.mkdtemp(prefix="run59_work2_")
os.makedirs(os.path.join(_w2, ".zcode", "skills", "format-agent-skill"))
os.chdir(_cwd1)
try:
    found2 = vtmod._find_skill_dir(work=_w2)
finally:
    os.chdir(_cwd)
run("work-zcode-copy",
    os.path.normpath(found2) == os.path.normpath(
        os.path.join(_w2, ".zcode", "skills", "format-agent-skill")))

# сам флаг --work в final_gate
rc, out = _run_script("final_gate.py", "--help")
run("final-gate-work-flag", rc == 0 and "--work" in out)


# ── 2) tz_tool build --pii ──────────────────────────────────────────────
_captured = {}
_orig_dispatch = tz_tool._dispatch
tz_tool._dispatch = lambda mod, argv: _captured.update(mod=mod, argv=argv)
try:
    tz_tool.cmd_build(argparse.Namespace(spec="s.json", out="o.docx",
                                         pii="keep"))
finally:
    tz_tool._dispatch = _orig_dispatch
run("build-pii-passthrough",
    _captured.get("mod") == "build_from_spec"
    and ["--pii", "keep"] in [_captured["argv"][i:i + 2]
                              for i in range(len(_captured["argv"]) - 1)])

rc, out = _run_script("tz_tool.py", "build", "--help")
run("build-pii-flag", rc == 0 and "--pii" in out)


# ── 3) check_description --text ─────────────────────────────────────────
_w3 = tempfile.mkdtemp(prefix="run59_desc_")
text = ("Доработка: в документе Заказ добавить проверку остатка на складе "
        "перед проведением. Если остатка меньше количества в заказе — "
        "проведение блокируется с сообщением пользователю. Отдельно "
        "нужен отчёт по заблокированным документам с разбивкой по "
        "складу и по менеджеру. Ожидаемый срок — две недели.")
rc, out = _run_script("check_description.py", "--work", _w3,
                      "--text", text)
run("desc-text-pass",
    rc == 0 and os.path.isfile(os.path.join(_w3, "описание_доработки.md"))
    and "описание есть" in out)

rc, out = _run_script("check_description.py", "--work", _w3,
                      "--text", "коротко")
run("desc-text-short-fail", rc == 42 and "СТОП (код 42)" in out)


# ── 4) check_layout: whitelist уровня <КОД> ─────────────────────────────
work = tempfile.mkdtemp(prefix="run59_layout_")
proj = os.path.join(work, "projects", "Тест")
vcode = os.path.join(proj, "версии", "ФР.000.00.00.0-59")
os.makedirs(vcode)
open(os.path.join(vcode, "вопросы_ответы_ФР.000.00.00.0-59.md"), "w",
     encoding="utf-8").write("вопросы")
open(os.path.join(vcode, "дифф_разделов.md"), "w", encoding="utf-8").write("дифф")
open(os.path.join(vcode, "чужой.md"), "w", encoding="utf-8").write("x")
rc, out = _run_script("check_layout.py", "--project", proj)
warns = [ln for ln in out.splitlines() if ln.startswith("[WARN")]
run("layout-whitelist-qa",
    not any("вопросы_ответы" in ln for ln in warns))
run("layout-whitelist-diff",
    not any("дифф_разделов" in ln for ln in warns))
run("layout-alien-still-warn",
    any("чужой.md" in ln for ln in warns))


fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)