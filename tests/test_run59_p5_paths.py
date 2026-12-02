# -*- coding: utf-8 -*-
"""Тест P5 (D2/D3/D4, прогон -59):
1) verify_template.find_format_agent ищет скилл от корня РАБОЧЕЙ папки
   (--work), а не только от cwd — запуск из projects/<имя> раньше FAIL;
2) render_md -o: существующая папка → файл ВНУТРИ неё (имя по шаблону),
   несуществующая папка → ошибка, не тихая запись в родителя.
Негатив (до фикса): cwd=подпапка → скилл не найден; -o папка → запись в
родителя. Позитив: обе ветки зелёные.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))
import verify_template
import render_md

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# 1) format-agent от work root
work = tempfile.mkdtemp()
os.makedirs(os.path.join(work, "format-agent-skill"))
sub = os.path.join(work, "projects", "Демо")
os.makedirs(sub)
_fa = verify_template._find_skill_dir(work=work)
run("fa-from-work", _fa.replace("\\", "/").endswith("format-agent-skill")
    and _fa.startswith(work))
os_cwd = os.getcwd()
try:
    os.chdir(sub)
    _fa2 = verify_template._find_skill_dir(work=work)
    run("fa-from-work-not-cwd", _fa2.startswith(work))
finally:
    os.chdir(os_cwd)

# 2) render_md имя итога при -o = папка (папка существует)
tz_dir = os.path.join(work, "тз", "ФР.1-59")
os.makedirs(tz_dir)
_out = render_md._resolve_out(tz_dir, "Заказчик_ТЗ_{КОД}_V1",
                              {"КОД": "ФР.1-59"})
run("render-out-in-dir",
    _out.replace("\\", "/").endswith("тз/ФР.1-59/Заказчик_ТЗ_ФР.1-59_V1.docx"))
# несуществующая папка → ошибка, не тихая запись
try:
    render_md._resolve_out(os.path.join(work, "нет", "ФР.1-59"),
                           "Заказчик_ТЗ_{КОД}_V1", {"КОД": "ФР.1-59"})
    run("render-out-missing-dir-error", False)
except SystemExit:
    run("render-out-missing-dir-error", True)

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
