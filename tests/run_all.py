# -*- coding: utf-8 -*-
"""Единый диспетчер тестов.

Режимы:
  quick      — короткие тесты preflight/deps-walk после локальной правки;
  regression — все standalone + Stage 2;
  full       — regression + DOCX golden tests (образцы обязательны).

По умолчанию full: совместимо с прежним назначением run_all.py, но теперь
отсутствие DOCX-образцов не маскируется под PASS.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = os.path.join(ROOT, "portable", "python", "python.exe")
if not os.path.exists(PY):
    PY = sys.executable

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

QUICK_TESTS = {"test_preflight_deps.py", "test_deps_walk.py"}
DEFAULT_TIMEOUT = 300
ELEMENT_TIMEOUT = 900


STATUSES = ("PASS", "FAIL", "SKIP", "INCOMPLETE", "NOT RUN")


def verdict(output):
    """Статус одного прогона по последней строке «ИТОГ: ...".

    Возвращает PASS / FAIL / SKIP / INCOMPLETE или None, если строки
    ИТОГ нет. SKIP/INCOMPLETE никогда не маскируются под PASS.
    """
    lines = (output or "").splitlines()
    for line in reversed(lines):
        upper = line.upper()
        if "ИТОГ:" not in upper:
            continue
        tokens = re.findall(r"[A-Z]+", upper)
        if "FAIL" in tokens:
            return "FAIL", line.strip()
        if "INCOMPLETE" in tokens:
            return "INCOMPLETE", line.strip()
        if "SKIP" in tokens:
            # PASS при явно заданном skipped > 0 — INCOMPLETE, не PASS.
            if "PASS" in tokens:
                m = re.search(r"SKIP=(\d+)", upper)
                if m and int(m.group(1)) > 0:
                    return "INCOMPLETE", line.strip()
                return "PASS", line.strip()
            return "SKIP", line.strip()
        if "PASS" in tokens:
            m = re.search(r"SKIP=(\d+)", upper)
            if m and int(m.group(1)) > 0:
                return "INCOMPLETE", line.strip()
            return "PASS", line.strip()
    return None, ""


def run(label, command, timeout, cwd=ROOT):
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout)
        elapsed = time.monotonic() - started
        status, detail = verdict(proc.stdout + "\n" + proc.stderr)
        if status == "SKIP":
            # явный SKIP (среда/условия, не регрессия) — сохраняем статус;
            # ненулевой код выхода превращает его в FAIL
            if proc.returncode != 0:
                status = "FAIL"
        elif proc.returncode == 2:
            status = "INCOMPLETE"
        elif proc.returncode != 0:
            status = "FAIL"
        elif status is None:
            status = "PASS"
        print(f"[{status}] {label} ({elapsed:.1f}s) — {detail or 'exit=' + str(proc.returncode)}")
        if status in ("FAIL", "INCOMPLETE"):
            tail = (proc.stdout + "\n" + proc.stderr).splitlines()[-18:]
            if tail:
                print("\n".join(tail))
        return status, elapsed
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - started
        captured = exc.stdout or b""
        if isinstance(captured, bytes):
            captured = captured.decode("utf-8", "replace")
        print(f"[FAIL] {label} ({elapsed:.1f}s) — timeout {timeout}s")
        if captured:
            print(captured.splitlines()[-10:])
        return "FAIL", elapsed
    except OSError as exc:
        elapsed = time.monotonic() - started
        print(f"[FAIL] {label} ({elapsed:.1f}s) — {exc}")
        return "FAIL", elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("quick", "regression", "full"),
                        default="full")
    parser.add_argument("--exclude-local-unica", action="store_true",
                        help="исключить тесты, требующие локальную Unica")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help="тайм-аут одного standalone/Stage 2 набора, секунд")
    parser.add_argument("--element-timeout", type=int, default=ELEMENT_TIMEOUT,
                        help="тайм-аут DOCX golden набора, секунд")
    args = parser.parse_args()
    if args.timeout < 1 or args.element_timeout < 1:
        parser.error("тайм-ауты должны быть положительными")

    all_standalone = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    excluded = []
    if args.exclude_local_unica:
        local_unica = {
            "test_preflight_unica.py",
            "test_preflight_unica_index.py",
            "test_preflight_unica_mcp.py",
            "test_preflight_unica_pf12.py",
            "test_unica_first_call_order.py",
            "test_unica_mcp_config.py",
            "test_unica_no_false_ready.py",
            "test_unica_probe_verdict.py",
            "test_unica_session_check.py",
            "test_unica_warmup_verdict.py",
        }
        excluded = [p for p in all_standalone
                    if os.path.basename(p) in local_unica]
        all_standalone = [p for p in all_standalone if p not in excluded]
    not_run = []
    if args.mode == "quick":
        kept = [p for p in all_standalone
                if os.path.basename(p) in QUICK_TESTS]
        not_run = [p for p in all_standalone if p not in kept]
        standalone = kept
    else:
        standalone = all_standalone

    results = []
    print(f"Режим: {args.mode}; Python: {PY}")
    print(f"Standalone: {len(standalone)}")

    for path in excluded:
        label = os.path.basename(path)
        results.append((label, "NOT RUN", 0.0))
        print(f"[NOT RUN] {label} — исключён: требуется локальная Unica")

    for path in not_run:
        label = os.path.basename(path)
        results.append((label, "NOT RUN", 0.0))
        print(f"[NOT RUN] {label} — не выбран режимом {args.mode}")

    for path in standalone:
        label = os.path.basename(path)
        results.append((label, *run(label, [PY, "-X", "utf8", "-I", path], args.timeout)))

    if args.mode in ("regression", "full"):
        results.append(("run_stage2_tests.py", *run(
            "run_stage2_tests.py",
            [PY, "-X", "utf8", os.path.join(HERE, "run_stage2_tests.py")],
            args.timeout)))

    if args.mode == "full":
        results.append(("run_tests.py --all --require-samples", *run(
            "run_tests.py --all --require-samples",
            [PY, "-X", "utf8", os.path.join(HERE, "run_tests.py"), "--all",
             "--require-samples"],
            args.element_timeout)))

    counts = {key: sum(1 for _, status, _ in results if status == key)
              for key in STATUSES}
    total_time = sum(duration for _, _, duration in results)
    slowest = sorted(results, key=lambda item: item[2], reverse=True)[:5]
    status = ("FAIL" if counts["FAIL"] else
              "INCOMPLETE" if counts["INCOMPLETE"] else
              "SKIP" if counts["SKIP"] and not counts["PASS"] else
              "PASS")

    print()
    print(f"[ИТОГ run_all] {status}: PASS={counts['PASS']}, "
          f"FAIL={counts['FAIL']}, SKIP={counts['SKIP']}, "
          f"INCOMPLETE={counts['INCOMPLETE']}, NOT RUN={counts['NOT RUN']}; "
          f"время={total_time:.1f}s")
    if slowest:
        print("Медленные этапы:")
        for label, duration_status, duration in slowest:
            print(f"  {duration:.1f}s [{duration_status}] {label}")

    report_dir = os.path.join(ROOT, "temp")
    os.makedirs(report_dir, exist_ok=True)
    report = os.path.join(
        report_dir, "test-run-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".txt")
    with open(report, "w", encoding="utf-8") as stream:
        stream.write(f"mode={args.mode}\nstatus={status}\n")
        stream.write(f"PASS={counts['PASS']} FAIL={counts['FAIL']} "
                     f"SKIP={counts['SKIP']} INCOMPLETE={counts['INCOMPLETE']} "
                     f"NOT RUN={counts['NOT RUN']}\n")
        stream.write(f"elapsed_seconds={total_time:.1f}\n")
        for label, item_status, duration in results:
            stream.write(f"{item_status}\t{duration:.3f}\t{label}\n")
    print(f"Отчёт: {os.path.relpath(report, ROOT)}")
    sys.exit(1 if status == "FAIL" else 2 if status == "INCOMPLETE" else 0)


if __name__ == "__main__":
    main()
