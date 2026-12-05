# -*- coding: utf-8 -*-
"""Тест main() preflight: сквозной запуск без NameError.

Дефект 2026-11-20 (живой прогон): в main() строки 721/730 ссылались
на несуществующий OUT (мусор рефакторинга) — префлайт печатал все
проверки, но падал в конце NameError. Негатив: рабочая папка с
projects/ (ветка check_layout) → returncode 0 и без NameError.
"""
import os
import subprocess
import sys
import tempfile
import io
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PF = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                  "scripts", "preflight.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts"))

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


work = tempfile.mkdtemp(prefix="pf-main-")
os.makedirs(os.path.join(work, "references", "business"))
os.makedirs(os.path.join(work, "projects", "demo", "references"))
open(os.path.join(work, "references", "business",
                  "Ромашка_ТЗ_ФР.X.01_V1.docx"), "w").write("b")
open(os.path.join(work, "projects", "demo", "references",
                  "Ромашка_ТЗ_ФР.X.01_V1.docx"), "w").write("b")

r = subprocess.run([PY, "-I", PF, "--work", work],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
# PF-03: свежая рабочая папка содержит обязательный FAIL (pinned packages) →
# ненулевой код возврата; падения отсутствующего результата НЕТ
run("no-crash", r.returncode == 1 and "NameError" not in (r.stderr or ""))
run("no-nameerror", "NameError" not in (r.stderr or ""))
run("report-printed", "== КОНЕЦ ОТЧЁТА" in (r.stdout or ""))

# R1: рабочая папка недоступна — тяжёлые проверки пропускаются
bad = tempfile.mkdtemp(prefix="pf-main-bad-")
os.rmdir(bad)  # папка отсутствует целиком
r2 = subprocess.run([PY, "-I", PF, "--work", bad],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
out2 = r2.stdout or ""
# PF-07/PF-03: check_write падает до внешних проверок — FAIL фиксируется,
# тяжёлые проверки не запускаются, find_config не запускается, итог 1
run("early-exit-no-unica", "Unica" not in out2 and "папка не существует" in out2)
run("early-exit-no-findconfig", "find_config" not in out2)
run("early-exit-exit-code", r2.returncode == 1)
run("early-exit-report", "КОНЕЦ ОТЧЁТА" in out2)

# --- W02: phase-aware entry point + агрегированный verdict + exit 0/1/2 ------
import preflight  # noqa: E402

preflight._reset_results()
preflight._register(preflight._OK, "ok-row")
run("phase-a-exit-2-when-deferred", preflight._final_exit_code("A") == 2)

preflight._reset_results()
preflight._register(preflight._OK, "ok-row")
preflight._register(preflight._DEFERRED, "v8project.yaml (work folder)", required=False)
run("phase-a-exit-2-with-deferred", preflight._final_exit_code("A") == 2)

preflight._reset_results()
preflight._register(preflight._FAIL, "blocker", required=True)
run("phase-a-exit-1-on-blocker", preflight._final_exit_code("A") == 1)

preflight._reset_results()
preflight._register(preflight._OK, "ok-row")
run("phase-all-exit-0", preflight._final_exit_code("all") == 0)

preflight._reset_results()
preflight._register(preflight._WARN, "warn-row", required=False)
run("phase-all-warn-exit-0", preflight._final_exit_code("all") == 0)

# --phase A через subprocess: Phase B row = DEFERRED, отчёт не заявляет готовность
work2 = tempfile.mkdtemp(prefix="pf-main-phase-a-")
os.makedirs(os.path.join(work2, "references"), exist_ok=True)
r3 = subprocess.run([PY, "-I", PF, "--work", work2, "--phase", "A", "--harness", "zcode"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
out3 = r3.stdout or ""
run("phase-a-reports-deferred", "DEFERRED" in out3)
run("phase-a-does-not-claim-ready", "не готов" in out3.lower() or "ожида" in out3.lower() or "отложен" in out3.lower())
run("phase-a-exit-not-0", r3.returncode != 0)

# --phase B через subprocess: Phase B rows dispatched, Phase A пропущен (не DEFERRED)
r4 = subprocess.run([PY, "-I", PF, "--work", work2, "--phase", "B", "--harness", "zcode"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
out4 = r4.stdout or ""
run("phase-b-no-findconfig", "[FAIL] find_config" not in out4
    and "запуск не удался" not in out4
    and "перезапустить сессию" not in out4)
run("phase-b-reports-not-deferred", "[DEFERRED]" not in out4
    and "Phase B отложена" not in out4)
run("phase-b-skips-phase-a-harness", "[WARN] харнесс" not in out4)
run("phase-b-does-not-claim-unica-ready",
    "не подтверждение полной готовности Unica" in out4)

saved_argv = sys.argv[:]
phase_main_output = io.StringIO()
phase_main_exit = None

def _stub_phase_a(_args):
    preflight._register(preflight._OK, "phase-a-ok", required=False)
    preflight._register(preflight._DEFERRED, "phase-b-deferred", required=False)

try:
    sys.argv = [PF, "--work", work2, "--phase", "A"]
    with mock.patch.object(preflight, "_main_body", side_effect=_stub_phase_a):
        with mock.patch.object(preflight, "emit_user_message") as emitted:
            with redirect_stdout(phase_main_output):
                try:
                    preflight.main()
                except SystemExit as exc:
                    phase_main_exit = exc.code
            run("main-phase-a-exact-exit-2", phase_main_exit == 2)
            run("main-phase-a-no-generic-error-message", emitted.call_count == 0)
            run("main-phase-a-reports-not-ready",
                "проект ещё не готов" in phase_main_output.getvalue().lower())
finally:
    sys.argv = saved_argv

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
