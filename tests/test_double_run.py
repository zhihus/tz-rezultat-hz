# -*- coding: utf-8 -*-
"""Тест §6.3 плана: повторяемость spec.json при неизменных входах
(двойной extract, включая состояние synonyms.json).

Компромисс (задокументирован в отчёте): meta.extracted_at — штамп
времени запуска, он намеренно ИСКЛЮЧАЕТСЯ из сравнения; всё остальное
содержимое spec обязано совпадать бит-в-бит.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, ".zcode", "skills", "tz-rezultat-hz",
                      "scripts", "extract_spec.py")
PY = os.path.join(ROOT, "portable", "python", "python.exe")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


SAMPLES = os.path.join(ROOT, "references", "business-tz")

# Без образцов проверять нечего: отсутствие образцов — условие среды,
# не регрессия → SKIP (exit 0), чтобы свежий клон оставался зелёным.
_samples = ([f for f in os.listdir(SAMPLES)
             if f.lower().endswith(".docx") and not f.startswith("~$")]
            if os.path.isdir(SAMPLES) else [])
if not _samples:
    print(f"[SKIP] no samples in {SAMPLES}")
    print("ИТОГ: SKIP (0/0)")
    sys.exit(0)

W = tempfile.mkdtemp(prefix="dbl-")
syn = os.path.join(W, "spec_synonyms.json")
json.dump({"merge": {}, "insufficient": []},
          open(syn, "w", encoding="utf-8"), ensure_ascii=False)

specs = []
for i in (1, 2):
    out = os.path.join(W, f"spec{i}.json")
    p = subprocess.run([PY, "-I", SCRIPT, "--folder", SAMPLES,
                        "--synonyms", syn, "-o", out],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    specs.append(json.load(open(out, encoding="utf-8")))


def _strip_time(d):
    d = json.loads(json.dumps(d))
    d.get("meta", {}).pop("extracted_at", None)
    return d


a, b = _strip_time(specs[0]), _strip_time(specs[1])
run("double-run-identical", a == b)
if a != b:
    for k in sorted(set(json.dumps(a, sort_keys=True).split()) ^
                    set(json.dumps(b, sort_keys=True).split()))[:10]:
        print("  diff token:", k[:80])

# с тем же synonyms.json повтор — тот же результат (детерминизм T3b)
run("synonyms-state-stable", specs[0]["meta"].get("samples")
    == specs[1]["meta"].get("samples"))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
