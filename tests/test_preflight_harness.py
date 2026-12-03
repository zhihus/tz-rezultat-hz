# -*- coding: utf-8 -*-
"""Тесты метки харнесса preflight (Unica: zcode|claude-code|codex, +other).

Негатив: неизвестное значение -> FAIL.
Позитив: zcode -> WARN (не OK): standalone-preflight не может проверить
живой pool инструментов сессии; claude-code/codex/other -> OK.
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_SCRIPTS = os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz", "scripts")
sys.path.insert(0, os.path.abspath(SKILL_SCRIPTS))

import preflight  # noqa: E402

results = []


def run(name, cond):
    results.append((name, bool(cond)))


# негатив: неизвестный харнесс
run("unknown-harness-fail", "FAIL" in preflight.check_harness("terminal"))

# zcode: WARN + ДЕЙСТВИЕ (не OK — не проверяется standalone)
import contextlib  # noqa: E402
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    out = preflight.check_harness("zcode")
txt = buf.getvalue()
run("zcode-warn", "[WARN]" in out and "WARN" in txt)
run("zcode-warn-detail", "AskUserQuestion" in out or "AskUserQuestion" in txt)
run("zcode-action", "ДЕЙСТВИЕ" in txt and "askUserQuestionAutoResolutionEnabled" in txt)
run("zcode-text-fallback-forbidden", "текстовый fallback запрещён" in txt)
run("zcode-not-ok", "[OK  ]" not in out and "[OK  ]" not in txt)

# claude-code / codex / other: OK
run("claude-code-ok", "[OK  ] харнесс" in preflight.check_harness("claude-code"))
run("codex-ok", "[OK  ] харнесс" in preflight.check_harness("codex"))
run("other-ok", "OK" in preflight.check_harness("other"))

fails = [n for n, ok in results if not ok]
for n, ok in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {n}")
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
