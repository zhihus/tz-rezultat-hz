# -*- coding: utf-8 -*-
"""Тесты Bootstrap Windows-ветки (change bootstrap-runtime, §5):

  * кодировка и РАЗБОР `bootstrap.ps1` именно Windows PowerShell 5.1
    (наличие PowerShell 7 НЕ заменяет проверку 5.1);
  * распаковка явным `%SystemRoot%\\System32\\tar.exe` — без опоры на
    первый `tar` из PATH (GNU/MSYS tar не понимает «локальный путь диска»).

Если Windows PowerShell 5.1 отсутствует, тест разбора явно помечается
[SKIP] и НЕ считается пройденным (в вердикте печатается skip‑счётчик);
остальные проверки (BOM, tar) выполняются всегда.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz")
PS1 = os.path.abspath(os.path.join(SKILL_DIR, "bootstrap.ps1"))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []
skips = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def skip(name, why):
    skips.append((name, why))
    print(f"[SKIP] {name} — {why}")


# --- Windows PowerShell 5.1 (именно 5.x, не 7+) ------------------------------

def _find_ps51():
    """Путь к powershell.exe с major-версией 5, иначе None.
    powershell.exe — Windows PowerShell 5.1; pwsh — PowerShell 7+ и
    проверку 5.1 НЕ заменяет."""
    exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if not exe:
        return None
    try:
        r = subprocess.run(
            [exe, "-NoProfile", "-Command",
             "$PSVersionTable.PSVersion.Major"],
            capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    if r.returncode == 0 and r.stdout.strip() == "5":
        return exe
    return None


def _parse_ok_with_ps51(ps1_path):
    """Разбор файла парсером PS 5.1. Возвращает True, если ошибок нет.
    Код возврата — единственный надёжный признак (консоль может отдать
    текст в cp1251-моджибейке)."""
    exe = _find_ps51()
    cmd = (
        "$e=$null;$t=$null;"
        "[System.Management.Automation.Language.Parser]::ParseFile("
        f"'{ps1_path}',[ref]$t,[ref]$e)|Out-Null;"
        "if($e -and $e.Count -gt 0){exit 1}else{exit 0}"
    )
    r = subprocess.run([exe, "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-Command", cmd], capture_output=True, text=True,
                       timeout=120)
    return r.returncode == 0


# --- BOM присутствует (детерминированная, всегда выполняется) ----------------

raw = open(PS1, "rb").read()
run("ps1: файл сохранён как UTF-8 с BOM", raw[:3] == b"\xef\xbb\xbf")

# --- разбор именно Windows PowerShell 5.1 -----------------------------------

if _find_ps51():
    run("ps1: разбор парсером Windows PowerShell 5.1 — без ошибок",
        _parse_ok_with_ps51(PS1))
else:
    skip("ps1: разбор парсером Windows PowerShell 5.1",
         "Windows PowerShell 5.1 отсутствует (наличие pwsh 7+ не заменяет)")

# --- распаковка нативным System32 tar (не зависит от PATH) -------------------

text = raw.decode("utf-8-sig")
run("ps1: распаковка через System32\\tar.exe (явный путь)",
    "System32" in text and re.search(r"tar\.exe", text) is not None
    and re.search(r"\$TarExe", text) is not None)
run("ps1: нет опоры на первый 'tar' из PATH (нет голого вызова)",
    re.search(r"(?m)^\s*&\s*tar\b", text) is None
    and re.search(r"(?m)^\s*tar\s+-", text) is None)

fails = [n for n, ok in results if not ok]
tag = "PASS" if not fails else "FAIL"
print(f"ИТОГ: {tag} ({len(results) - len(fails)}/{len(results)}"
      f", skip={len(skips)})")
sys.exit(1 if fails else 0)
