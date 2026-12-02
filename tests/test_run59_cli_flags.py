# -*- coding: utf-8 -*-
"""Тесты GROUP 2 (run-59-fixes): CLI-флаги конвейера.

Проверяют ЧЕТЫРЕ флага, каждый через subprocess (как вызовет агент):
1) final_gate.py --work <папка> — флаг существует и прокидывается в
   filled_cmd (verify_template --work);
2) tz_tool.py build --pii {sanitize,keep} — флаг существует в build-
   подкоманде и прокидывается в build_from_spec; build_from_spec.py
   принимает --pii;
3) check_description.py --text "<описание>" — сам пишет файл
   описание_доработки.md в рабочей папке и запускает обычный поток
   (реальное описание → код 0 + файл на диске; заполнитель → код 42);
4) check_layout.py — НЕ WARN на вопросы_ответы_<КОД>.md и
   дифф_разделов.md на уровне версии/<КОД>/ (расширенный белый список).

Негативы (до фикса) первыми: rc==2 (unrecognized) / 0 вхождений флага /
WARN на дифф_разделов. Позитив: все ветки зелёные.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SC = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts")
FINAL_GATE = os.path.join(SC, "final_gate.py")
TZ_TOOL = os.path.join(SC, "tz_tool.py")
BUILD_FROM_SPEC = os.path.join(SC, "build_from_spec.py")
CHECK_DESC = os.path.join(SC, "check_description.py")
CHECK_LAYOUT = os.path.join(SC, "check_layout.py")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def run_script(script, *args):
    """Запускает скрипт portable Python'ом в изолированном режиме."""
    p = subprocess.run([sys.executable, "-I", script] + list(args),
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def read_src(script):
    with open(script, encoding="utf-8") as fh:
        return fh.read()


# ============================================================
# 1) final_gate.py --work <папка>
# ============================================================
# негатив (до фикса): --help без --work; в исходнике нет прокидки в filled_cmd
rc, out = run_script(FINAL_GATE, "--help")
run("fg-work-in-help", rc == 0 and "--work" in out)
fg_src = read_src(FINAL_GATE)
run("fg-work-threaded", '["--work", args.work]' in fg_src)

# ============================================================
# 2) tz_tool.py build --pii {sanitize,keep} + build_from_spec --pii
# ============================================================
tmp = tempfile.mkdtemp(prefix="run59-")
spec_path = os.path.join(tmp, "spec.json")  # несуществующий — хватит для argparse
# негатив (до фикса): build-подкоманда отклоняет --pii → rc==2
rc, out = run_script(TZ_TOOL, "build", spec_path, "-o",
                     os.path.join(tmp, "o.docx"), "--pii", "keep")
run("tztool-build-pii-accepted", rc != 2)
rc, out = run_script(TZ_TOOL, "build", "--help")
run("tztool-build-pii-in-help", rc == 0 and "--pii" in out)
tt_src = read_src(TZ_TOOL)
run("tztool-build-pii-threaded", '["--pii", args.pii]' in tt_src)
# build_from_spec принимает --pii (до фикса: unrecognized → rc==2)
rc, out = run_script(BUILD_FROM_SPEC, spec_path, "--pii", "keep")
run("bfs-pii-accepted", rc != 2)
rc, out = run_script(BUILD_FROM_SPEC, "--help")
run("bfs-pii-in-help", rc == 0 and "--pii" in out)

# ============================================================
# 3) check_description.py --text "<описание>"
# ============================================================
REAL = ("Разработать механизм распределения трудозатрат по операциям "
        "производственного контура: при нажатии кнопки «Рассчитать данные» "
        "на форме АРМ система должна зафиксировать выполнение операции в "
        "новом регистре сведений и заблокировать повторный пересчёт до "
        "проведения документа производственной операции.")
assert len(REAL) >= 200
work = tempfile.mkdtemp(prefix="run59-desc-")
desc_file = os.path.join(work, "описание_доработки.md")
# негатив (до фикса): --text unrecognized → rc==2; после: код 0 + файл на диске
rc, out = run_script(CHECK_DESC, "--work", work, "--text", REAL)
run("cd-text-real-ok", rc == 0 and os.path.isfile(desc_file))
# заполнитель → код 42 (до фикса: rc==2)
rc, out = run_script(CHECK_DESC, "--work", work, "--text",
                     "впишите сюда описание доработки")
run("cd-text-placeholder-42", rc == 42)

# ============================================================
# 4) check_layout.py — белый список уровня версии/<КОД>/
# ============================================================
proj = tempfile.mkdtemp(prefix="run59-layout-")
os.makedirs(os.path.join(proj, "тз"))
code = "ФР.1-59"
vd = os.path.join(proj, "версии", code)
os.makedirs(vd)
with open(os.path.join(vd, f"вопросы_ответы_{code}.md"), "w",
          encoding="utf-8") as fh:
    fh.write("Вопросы\n")
with open(os.path.join(vd, "дифф_разделов.md"), "w",
          encoding="utf-8") as fh:
    fh.write("Изменённые фрагменты\n")
# негатив (до фикса): дифф_разделов.md → WARN «не версия-N и не temp»
rc, out = run_script(CHECK_LAYOUT, "--project", proj)
run("cl-diff-no-warn", "дифф_разделов" not in out)
run("cl-qa-no-warn", "вопросы_ответы" not in out)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} "
      f"({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)