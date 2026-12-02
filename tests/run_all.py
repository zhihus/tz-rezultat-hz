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


def verdict(output):
    lines = (output or "").splitlines()
    for line in reversed(lines):
        upper = line.upper()
        if "ИТОГ:" in upper:
            if "FAIL" in upper:
                return "FAIL", line.strip()
            if "INCOMPLETE" in upper or "SKIP" in upper:
                return "INCOMPLETE", line.strip()
            if "PASS" in upper:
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
        if proc.returncode == 2:
            status = "INCOMPLETE"
        elif proc.returncode != 0:
            status = "FAIL"
        elif status is None:
            status = "PASS"
        if status == "PASS" and proc.returncode != 0:
            status = "FAIL"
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
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help="тайм-аут одного standalone/Stage 2 набора, секунд")
    parser.add_argument("--element-timeout", type=int, default=ELEMENT_TIMEOUT,
                        help="тайм-аут DOCX golden набора, секунд")
    args = parser.parse_args()
    if args.timeout < 1 or args.element_timeout < 1:
        parser.error("тайм-ауты должны быть положительными")

    standalone = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    if args.mode == "quick":
        standalone = [p for p in standalone
                      if os.path.basename(p) in QUICK_TESTS]

    results = []
    print(f"Режим: {args.mode}; Python: {PY}")
    print(f"Standalone: {len(standalone)}")

    for path in standalone:
        label = os.path.basename(path)
        results.append(run(label, [PY, "-I", path], args.timeout))

    if args.mode in ("regression", "full"):
        results.append(run(
            "run_stage2_tests.py",
            [PY, os.path.join(HERE, "run_stage2_tests.py")],
            args.timeout))

    if args.mode == "full":
        results.append(run(
            "run_tests.py --all --require-samples",
            [PY, os.path.join(HERE, "run_tests.py"), "--all",
             "--require-samples"],
            args.element_timeout))

    counts = {key: sum(1 for status, _ in results if status == key)
              for key in ("PASS", "FAIL", "INCOMPLETE")}
    total_time = sum(duration for _, duration in results)
    slowest = sorted(results, key=lambda item: item[1], reverse=True)[:5]
    status = ("FAIL" if counts["FAIL"] else
              "INCOMPLETE" if counts["INCOMPLETE"] else "PASS")

    print()
    print(f"[ИТОГ run_all] {status}: PASS={counts['PASS']}, "
          f"FAIL={counts['FAIL']}, INCOMPLETE={counts['INCOMPLETE']}; "
          f"время={total_time:.1f}s")
    if slowest:
        print("Медленные этапы:")
        for (item_status, duration), label in zip(
                sorted(results, key=lambda item: item[1], reverse=True)[:5],
                [None] * min(5, len(results))):
            pass
        for duration_status, duration in slowest:
            print(f"  {duration:.1f}s [{duration_status}]")

    report_dir = os.path.join(ROOT, "temp")
    os.makedirs(report_dir, exist_ok=True)
    report = os.path.join(
        report_dir, "test-run-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".txt")
    with open(report, "w", encoding="utf-8") as stream:
        stream.write(f"mode={args.mode}\nstatus={status}\n")
        stream.write(f"PASS={counts['PASS']} FAIL={counts['FAIL']} "
                     f"INCOMPLETE={counts['INCOMPLETE']}\n")
        stream.write(f"elapsed_seconds={total_time:.1f}\n")
        for (item_status, duration), label in zip(results, [
                os.path.basename(p) for p in standalone] +
                (["run_stage2_tests.py"] if args.mode in ("regression", "full") else []) +
                (["run_tests.py --all --require-samples"] if args.mode == "full" else [])):
            stream.write(f"{item_status}\t{duration:.3f}\t{label}\n")
    print(f"Отчёт: {os.path.relpath(report, ROOT)}")
    sys.exit(1 if status == "FAIL" else 2 if status == "INCOMPLETE" else 0)


if __name__ == "__main__":
    main()
