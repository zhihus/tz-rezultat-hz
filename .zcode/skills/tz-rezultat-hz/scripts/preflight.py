# -*- coding: utf-8 -*-
"""preflight.py — Шаг 1 скилла tz-rezultat-hz одним вызовом.

Скрипт делает все проверки окружения сам и печатает плоский отчёт:
OK/FAIL по каждой позиции + готовые действия. Модель читает отчёт и
действует по строкам «ДЕЙСТВИЕ:». Ничего не спрашивает, интерактив —
нет (контракт слабой модели).

Использование:
  python preflight.py --work <рабочая папка> --harness zcode|claude-code|codex|other       [--phase A|B|all]

Код возврата: 0 — запрошенный объём завершён (Phase A в --phase A невозможен —
см. 2); 1 — есть обязательный [FAIL]/[INCOMPLETE]/[SKIP] или блокировка;
2 — Phase A прошла, но Phase B отложена/не выполнена (--phase A).
find_config выполняется отдельно в Phase B preparation после первого unica.view; Preflight его не запускает.

Режимы фаз (--phase):
  A    — только Phase A; Phase B строки печатаются как DEFERRED, отчёт
         явно сообщает, что проект ещё не готов; без блокеров — код 2;
  B    — только Phase B; Phase A строки пропускаются (standalone) или
         переиспользуются через --run-id (W06 same-run handoff);
  all  — обе фазы (дефолт).
"""

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Обязательные импорты рантайма — единый источник (scripts/tz_common.py,
# рядом с preflight.py в каноне и в зеркале конвейер/).
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def _ensure_skill_path():
    """Идемпотентно добавляет _SKILL_DIR в sys.path (по одному разу)."""
    if _SKILL_DIR not in sys.path:
        sys.path.insert(0, _SKILL_DIR)
    if _SCRIPTS_DIR not in sys.path:
        sys.path.insert(0, _SCRIPTS_DIR)


_ensure_skill_path()
from tz_common import required_imports_probe  # noqa: E402
from user_messages import emit_user_message, has_emitted_blocking_user_message  # noqa: E402

# Печать → кодовая страница консоли: «→»/«…» и кириллица могут падать в
# cp1251/cp866 и превращаться в ложные FAIL/exception после успешного
# переноса. Делаем вывод устойчивым к кодировке (реконфигурация на этапе
# импорта, раньше любого печатающего кода).
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

_OK = "OK  "
_FAIL = "FAIL"
_WARN = "WARN"
_SKIP = "SKIP"
_NOT_APPLICABLE = "NOT_APPLICABLE"
_INCOMPLETE = "INCOMPLETE"
_DEFERRED = "DEFERRED"
_FIXED = "ИСПРАВЛЕНО"

# Реестр результатов проверок (PF-03): каждая зарегистрированная строка
# [OK]/[FAIL]/[WARN]/[SKIP]/[NOT_APPLICABLE]/[INCOMPLETE]/[ИСПРАВЛЕНО] даёт
# один результат; ДЕЙСТВИЕ/прогресс-строки в реестр НЕ попадают.
_RESULTS = []


def _register(status, name, required=None, detail=""):
    """Зарегистрировать результат проверки. required=None → обязательные
    только блокирующие статусы (FAIL/INCOMPLETE/SKIP); WARN/OK/ИСПРАВЛЕНО/
    NOT_APPLICABLE — необязательны."""
    if status not in (_OK, _FAIL, _WARN, _SKIP, _NOT_APPLICABLE, _INCOMPLETE, _DEFERRED, _FIXED):
        return
    if required is None:
        required = status in (_FAIL, _INCOMPLETE, _SKIP)
    _RESULTS.append({"status": status, "name": name, "required": required,
                     "detail": detail or ""})


def _user_message_for(status, name, detail, required=None):
    """Точное соответствие диагностического результата готовому сообщению."""
    if status not in (_FAIL, _WARN, _SKIP, _INCOMPLETE):
        return None
    if status in (_FAIL, _SKIP, _INCOMPLETE) and required is False:
        return None
    n, d = (name or "").lower(), (detail or "").lower()
    if n == "runtime" or n == "pinned packages":
        return "python_runtime"
    if n == "format-agent":
        return "format_agent_unavailable"
    if n == "grilling":
        return "grilling_missing" if status != _WARN else "grilling_optional"
    if n == "skills":
        if "tz-1c-style" in d:
            return "style_missing"
        if "tz-rezultat-hz" in d:
            return "skill_missing"
    if n == "рабочая папка":
        return "workdir_missing" if "не существует" in d else "workdir_not_writable"
    if n == "powershell":
        return "powershell_unavailable"
    if n == "wscript":
        return "wscript_unavailable"
    if n == "рендер":
        return "renderers_unavailable"
    if n == "раскладка проектов":
        return "project_layout_invalid"
    if n == "образцы" and status in (_FAIL, _SKIP, _INCOMPLETE):
        return "sample_layout_error"
    if n == "проект" and status in (_FAIL, _SKIP, _INCOMPLETE):
        return "project_manifest_invalid"
    if n == "settings" and status == _WARN and "не читается" in d:
        return "settings_unavailable"
    if n == "deps":
        if "неизвестная запись" in d or "не задана в шаблоне" in d:
            return "deps_unknown_component"
        if "строка" in d and ("невер" in d or "некоррект" in d or "ошиб" in d):
            return "deps_row_invalid"
        if "рассинхронились" in d or "отключена" in d or "required/platforms" in d:
            return "deps_config_invalid"
        if "не читается" in d or "отсутствует" in d:
            return "deps_list_missing"
    if n == "unica link":
        return "unica_missing"
    if n in ("unica plugin", "unica bootstrap"):
        if "runtime-manifest" in d or ".mcp.json" in d:
            return "unica_manifest_missing"
        return "unica_runtime_missing"
    if n == "unica":
        if "runtime-manifest" in d:
            return "unica_manifest_missing"
        return "unica_missing"
    if n == "unica runtime":
        if status in (_FAIL, _INCOMPLETE, _SKIP):
            return "unica_runtime_incomplete"
        if "обнов" in d or "сервер" in d or "соединен" in d:
            return "unica_update_unavailable"
        return None
    if n == "unica handshake":
        return "unica_not_responding"
    if n == "unica session" and status in (_FAIL, _SKIP, _INCOMPLETE):
        return "unica_session_missing"
    if n == "unica v8project":
        return "v8project_invalid"
    if n == "preflight":
        return "preflight_unexpected"
    if status in (_FAIL, _SKIP, _INCOMPLETE):
        return "preflight_unexpected"
    return None


def _line(status, name, detail="", required=None, user_message=None):
    line = f"[{status}] {name}: {detail}" if detail else f"[{status}] {name}"
    print(line)
    _register(status, name, required, detail)
    message_key = (_user_message_for(status, name, detail, required)
                   if user_message is None else user_message)
    if message_key:
        emit_user_message(message_key)
    return line


def _reset_results():
    global _HANDOFF_STATE, _HANDOFF_ERROR
    _RESULTS.clear()
    _HANDOFF_STATE = "none"
    _HANDOFF_ERROR = ""


def _blocking_results():
    """Результаты, блокирующие итог: required FAIL/INCOMPLETE/SKIP."""
    return [r for r in _RESULTS
            if r["status"] in (_FAIL, _INCOMPLETE, _SKIP) and r["required"]]


def _final_exit_code(phase="all"):
    """Итоговый код возврата (контракт 0/1/2):
    1 — обязательные FAIL/INCOMPLETE/SKIP;
    2 — Phase A прошла, Phase B ещё не выполнялась (--phase A);
    0 — запрошенный объём завершён."""
    if _blocking_results():
        return 1
    if phase == "A":
        return 2
    return 0


_HARNESS = {
    "zcode": "ZCode выбран; AskUserQuestion и documents:visual-judge требуют проверки в активной сессии",
    "claude-code": "Claude Code — вопросы инструментом, визуальная приёмка постранично",
    "codex": "Codex — вопросы ТОЛЬКО текстом в конце ответа, приёмка постранично",
    "other": "другой: вопросы ТОЛЬКО текстом в конце ответа, визуальная приёмка постранично",
}


def check_harness(harness):
    detail = _HARNESS.get(harness)
    if detail is None:
        line = _line(_FAIL, "харнесс", "неизвестное значение --harness: %s"
                     " (Unica: zcode|claude-code|codex, или other)" % harness)
    elif harness == "zcode":
        # Standalone preflight cannot inspect the live session tool pool or
        # ZCode application settings. Never report AskUserQuestion as available
        # merely because the user selected --harness zcode.
        line = _line(_WARN, "харнесс", detail)
        _line("ДЕЙСТВИЕ", "",
              "preflight WARN означает только невозможность проверки, не отсутствие; "
              "агент: проверить интерактивную сессию ОСНОВНОГО агента "
              "(не subagent/remote headless); AskUserQuestion — встроенный resident "
              "tool, ToolSearch не нужен; проверить его в списке инструментов и "
              "подтвердить, что "
              "askUserQuestionAutoResolutionEnabled выключен; если инструмент "
              "недоступен или настройка не подтверждена — остановиться; "
              "текстовый fallback запрещён")
    else:
        line = _line(_INCOMPLETE, "харнесс",
                     "поддерживается только ZCode (см. evidence ZCODE_SESSION_ID / "
                     "лог zcode); харнесс '%s' не поддерживается — не PASS" % harness,
                     required=True)
    return line or ""


_PINNED_IMPORT = {
    "python-docx": "docx",
    "pyyaml": "yaml",
    "pymupdf": "pymupdf",
    "lxml": "lxml",
    "pywin32": "win32com",
}
_PINNED_DEFAULT = ("python-docx", "PyYAML", "PyMuPDF", "lxml")
_PINNED_WIN = ("pywin32",)


def _target():
    """Платформенный таргет рантайма: win-x64 | linux-x64 | darwin-arm64.

    Windows: только x64-архитектура (AMD64/x86_64) — остальные (ARM64 и
    неизвестные) не классифицируются как win-x64."""
    import platform
    sysname, machine = platform.system(), platform.machine()
    if sysname == "Windows" and machine in ("AMD64", "x86_64"):
        return "win-x64"
    if sysname == "Linux":
        return "linux-x64" if machine in ("x86_64", "AMD64") else None
    if sysname == "Darwin":
        return "darwin-arm64" if machine == "arm64" else None
    return None


def _pinned_default_for(target=None):
    """Пин-список под платформу: pywin32 — ТОЛЬКО win-x64."""
    target = target or _target()
    pkgs = list(_PINNED_DEFAULT)
    if target == "win-x64":
        pkgs += list(_PINNED_WIN)
    return tuple(pkgs)


def _pinned_modules(packages):
    mods = []
    for p in packages:
        key = str(p).strip().lower()
        mods.append(_PINNED_IMPORT.get(key, key))
    return "import " + ", ".join(mods)


def _runtime_python_slice():
    """Фрагмент рантайма: валидный python из манифеста Bootstrap, запуск.
    Preflight НЕ ставит Python сам — при отсутствии даёт ДЕЙСТВИЕ."""
    _ensure_skill_path()
    import bootstrap
    root = bootstrap._resolve_root()
    m = bootstrap.read_manifest(root)
    py = bootstrap.active_python(root, m)
    if not py:
        _line(_FAIL, "runtime", "валидный рантайм отсутствует (нет манифеста/интерпретатора)")
        _line("ДЕЙСТВИЕ", "",
              "агент: запустите Bootstrap — bootstrap.ps1 (Windows) / bootstrap.sh (Linux)")
        return None
    _line(_OK, "runtime", py)
    return py


def _pinned_probe_slice(py=None, packages=None):
    """Фрагмент pinned packages: пробный импорт именно перечисленных пакетов."""
    packages = packages or _pinned_default_for()
    if py is None:
        py = _runtime_python_slice()
        if py is None:
            return None
    mods = _pinned_modules(packages)
    try:
        r = subprocess.run([py, "-c", mods], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            _line(_FAIL, "pinned packages",
                  "импорт не прошёл: %s" % (r.stderr or "")[:120])
            _line("ДЕЙСТВИЕ", "", "агент: запустите Bootstrap --rebuild")
            return None
    except Exception as e:
        _line(_FAIL, "pinned packages", "проверка не удалась: %s" % str(e)[:120])
        _line("ДЕЙСТВИЕ", "", "агент: запустите Bootstrap --rebuild")
        return None
    _line(_OK, "pinned packages", "; ".join(packages))
    return py


def check_runtime():
    """Активный рантайм — из манифеста Bootstrap (совместимость: python +
    pinned packages одной проверкой)."""
    py = _runtime_python_slice()
    if py:
        _pinned_probe_slice(py)


def _gen_py_root():
    base = os.environ.get("TEMP") or os.environ.get("TMP") or tempfile.gettempdir()
    return os.path.join(base, "gen_py")


def _gen_py_corrupt_dirs(gen_py_root=None):
    """Папки gen_py с .pyc, но без .py — мёртвый кэш pywin32."""
    root = gen_py_root or _gen_py_root()
    corrupt = []
    if not os.path.isdir(root):
        return corrupt
    for ver in os.listdir(root):
        ver_dir = os.path.join(root, ver)
        if not os.path.isdir(ver_dir):
            continue
        for guid in os.listdir(ver_dir):
            gx = os.path.join(ver_dir, guid)
            if not os.path.isdir(gx):
                continue
            files = os.listdir(gx)
            pyc = any(f.endswith(".pyc") for f in files)
            for sub in files:
                sub_path = os.path.join(gx, sub)
                if os.path.isdir(sub_path):
                    try:
                        if any(f.endswith(".pyc") for f in os.listdir(sub_path)):
                            pyc = True
                    except OSError:
                        pass
            py = any(f.endswith(".py") for f in files)
            if pyc and not py:
                corrupt.append(gx)
    return corrupt


def _repair_gen_py_cache(dirs, gen_py_root=None):
    """Мёртвый кэш не удаляем, а переносим в Temp/gen_py_backup/<guid>;
    pywin32 пересоздаст заглушки при следующем импорте. Возвращает список
    пунктов назначения."""
    root = gen_py_root or _gen_py_root()
    backup_root = os.path.join(os.path.dirname(root), "gen_py_backup")
    os.makedirs(backup_root, exist_ok=True)
    destinations = []
    for gx in dirs:
        guid = os.path.basename(gx)
        dst = os.path.join(backup_root, guid)
        n = 2
        while os.path.exists(dst):
            dst = os.path.join(backup_root, "%s.%d" % (guid, n))
            n += 1
        shutil.move(gx, dst)
        destinations.append(dst)
    return destinations


def _pdf_readable(path):
    """PDF реально создан: есть файл, начинается с %PDF, размер разумный."""
    try:
        if not os.path.isfile(path):
            return False, "файл не создан"
        size = os.path.getsize(path)
        if size < 200:
            return False, "PDF слишком мал (%d байт)" % size
        with open(path, "rb") as f:
            if f.read(5) != b"%PDF-":
                return False, "не PDF (нет магии %PDF)"
        try:
            import pymupdf  # PyMuPDF: читаем число страниц
        except ImportError:
            return True, "%d байт (pymupdf недоступен — магии и размера достаточно)" % size
        try:
            doc = pymupdf.open(path)
            pages = doc.page_count
            doc.close()
        except Exception as e:
            return False, "PDF не читается (%s)" % str(e)[:100]
        if pages < 1:
            return False, "PDF без страниц"
        return True, "%d байт, %d стр." % (size, pages)
    except Exception as e:
        return False, "чтение PDF не удалось: %s" % str(e)[:100]


def check_word_com(gen_py_root=None, repair_cache=False):
    """Word COM (win-x64): реальный пробный рендер — открыть крошечный DOCX
    и экспортировать в PDF (не только «запустился и закрылся»). PF-11:
    PDF обязан существовать, быть непустым и читаемым; COM-объекты
    закрываются в finally.

    Повреждённый gen_py-кэш по умолчанию не перемещается: Preflight сообщает
    WARN и оставляет его без изменений. repair_cache=True предназначен только
    для отдельного явного вызова обслуживания, не для фазового Preflight.

    Изоляция от пользователя: Preflight НЕ подключается к пользовательскому
    экземпляру Word — GetActiveObject запрещён. Всегда создаём свой
    экземпляр через DispatchEx и закрываем только его. Документ закрывается
    через Close(False) в finally; ошибки закрытия/Quit диагностируются, но
    не скрывают исходную ошибку рендеринга."""
    if _target() != "win-x64":
        _line(_NOT_APPLICABLE, "Word COM", "не Windows (Word COM — только win-x64)", required=False)
        return
    corrupt = _gen_py_corrupt_dirs(gen_py_root)
    if corrupt and repair_cache:
        _repair_gen_py_cache(corrupt, gen_py_root)
    elif corrupt:
        _line(_WARN, "Word COM",
              "обнаружен повреждённый pywin32 gen_py-кэш; Preflight не изменяет его")
        _line("ДЕЙСТВИЕ", "",
              "агент: восстановить gen_py отдельной операцией и повторить проверку Word COM; "
              "при необходимости использовать LibreOffice")
        return
    try:
        import win32com.client
    except ImportError:
        _line(_WARN, "Word COM", "pywin32 не установлен — проверить Word не могу")
        _line("ДЕЙСТВИЕ", "", "агент: проверить Word вручную (COM-рендер) или продолжить с LibreOffice")
        return
    import tempfile
    word = None
    doc = None
    tmp = None
    launch_err = None
    render_err = None
    close_err = None
    quit_err = None
    try:
        # ВСЕГДА свой экземпляр: пользовательский Word не трогаем и не
        # подключаемся к нему.
        word = win32com.client.DispatchEx("Word.Application")
        try:
            word.Visible = False
            word.DisplayAlerts = 0
        except Exception:
            pass
        tmp = tempfile.mkdtemp(prefix="word-com-check-")
        tiny = os.path.join(tmp, "tiny.docx")
        pdf = os.path.join(tmp, "tiny.pdf")
        try:
            from docx import Document
            d = Document(); d.add_paragraph("preflight"); d.save(tiny)
        except ImportError:
            # python-docx недоступна — пробный документ не создать;
            # честный вердикт: рендер не проверен, не «OK»
            _line(_WARN, "Word COM", "python-docx недоступна — пробный рендер не выполнить")
            _line("ДЕЙСТВИЕ", "", "агент: Word не проверен; при невозможности — продолжить с LibreOffice")
            return
        doc = word.Documents.Open(tiny)
        try:
            doc.ExportAsFixedFormat(pdf, 0)  # wdExportFormatPDF = 0
        except Exception as e:
            # wdExportFormatPDF-аргумент отличается по версиям — пробуем
            # явный константный вариант
            try:
                doc.ExportAsFixedFormat(pdf, 17)  # wdExportFormatPDF
            except Exception:
                raise e
        ok, why = _pdf_readable(pdf)
        if not ok:
            render_err = why
    except Exception as e:
        launch_err = e
    finally:
        try:
            if doc is not None:
                doc.Close(False)  # НИКОГДА ничего не сохранять
        except Exception as e:
            close_err = e
        try:
            if word is not None:
                word.Quit()
        except Exception as e:
            quit_err = e
        if tmp and os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)
    if launch_err is not None:
        _line(_WARN, "Word COM", "не запустился/не рендерит: %s" % str(launch_err)[:120])
        _line("ДЕЙСТВИЕ", "", "агент: проверить LibreOffice; отсутствие И Word, И LibreOffice — доложить")
        return
    if render_err is not None:
        _line(_WARN, "Word COM", "конверт DOCX→PDF не прошёл: %s" % render_err)
        _line("ДЕЙСТВИЕ", "", "агент: полагаться на LibreOffice; запасной рендер не проверен")
        return
    if close_err is not None:
        _line(_WARN, "Word COM", "документ не закрылся: %s" % str(close_err)[:120])
        _line("ДЕЙСТВИЕ", "", "агент: проверить, что наш временный документ не остался открытым")
        return
    if quit_err is not None:
        _line(_WARN, "Word COM", "рендер прошёл, но Word не закрылся: %s" % str(quit_err)[:120])
        _line("ДЕЙСТВИЕ", "", "агент: проверить, что процесс Word не остался висеть")
        return
    _line(_OK, "Word COM", "запуск + рендер DOCX→PDF прошёл")



def _soffice_candidates(env="TZ_SOFFICE", home=None, program_files=None,
                        program_files_x86=None, local_app_data=None,
                        portable_root=None):
    """Явные кандидаты без гадательных путей: TZ_SOFFICE → PATH →
    Program Files → scoop → LocalAppData → portable/. Только существующие
    абсолютные пути (bare-имя «soffice» остаётся — это PATH-проба)."""
    home = home or os.path.expanduser("~")
    if program_files is None:
        program_files = os.environ.get("ProgramFiles") or os.environ.get("PROGRAMFILES") or ""
    if program_files_x86 is None:
        program_files_x86 = (os.environ.get("ProgramFiles(x86)")
                             or os.environ.get("PROGRAMFILES(X86)") or "")
    if local_app_data is None:
        local_app_data = os.environ.get("LOCALAPPDATA") or ""
    root = portable_root or os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

    cands = []
    if env:
        v = os.environ.get(env)
        if v:
            cands.append(v)
    cands.append("soffice")
    for base in (program_files, program_files_x86):
        if base:
            p = os.path.join(base, "LibreOffice", "program", "soffice.exe")
            if os.path.exists(p):
                cands.append(p)
    scoop_root = os.path.join(home, "scoop", "apps", "libreoffice")
    if os.path.isdir(scoop_root):
        for ver in sorted(os.listdir(scoop_root)):
            p = os.path.join(scoop_root, ver, "LibreOffice", "program", "soffice.exe")
            if os.path.exists(p):
                cands.append(p)
    if local_app_data:
        p = os.path.join(local_app_data, "Programs", "LibreOffice",
                         "program", "soffice.exe")
        if os.path.exists(p):
            cands.append(p)
    for rel in (os.path.join("portable", "libreoffice", "program", "soffice.exe"),
                os.path.join("portable", "libreoffice", "soffice")):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            cands.append(p)
    return cands


def check_libreoffice():
    """Наличие + ЖИВОЙ headless-конверт DOCX→PDF (присутствие ≠ работоспособность)."""
    soffice = None
    for cand in _soffice_candidates():
        found = cand if os.path.isfile(cand) else shutil.which(cand)
        if found:
            soffice = found
            break
    if not soffice:
        # НЕ проблема (правило Шага 1 п.3): докладывать только в паре с отсутствием Word
        return [_line(_WARN, "LibreOffice",
                      "не найден — НЕ проблема при живом Word (запасной "
                      "рендер): конверт DOCX→PDF недоступен"),
                _line("ДЕЙСТВИЕ", "", "агент: рендер — только Word COM")]
    # живой конверт: крошечный DOCX → PDF во временную папку
    import tempfile
    tmp = tempfile.mkdtemp(prefix="lo-check-")
    try:
        from docx import Document
        tiny = os.path.join(tmp, "tiny.docx")
        d = Document(); d.add_paragraph("preflight"); d.save(tiny)
        try:
            r = subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, tiny],
                capture_output=True, timeout=120)
            rc = r.returncode
        except subprocess.TimeoutExpired:
            return [_line(_WARN, "LibreOffice", "конверт не укладывается в 120 с — запасной рендер не работает"),
                    _line("ДЕЙСТВИЕ", "", "агент: полагаться на Word COM; запасной рендер сломан")]
        pdf = os.path.join(tmp, "tiny.pdf")
        ok, why = _pdf_readable(pdf)
        if ok:
            return [_line(_OK, "LibreOffice", f"конверт DOCX→PDF прошёл, PDF читаем ({soffice})")]
        return [_line(_WARN, "LibreOffice", f"конверт не удался (exit {rc}): {why}"),
                _line("ДЕЙСТВИЕ", "", "агент: полагаться на Word COM; запасной рендер сломан")]
    except Exception as e:
        return [_line(_WARN, "LibreOffice", f"конверт не удался: {str(e)[:120]}"),
                _line("ДЕЙСТВИЕ", "", "агент: полагаться на Word COM; запасной рендер сломан")]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_format_agent(work, prepare=False, require_work_copy=False):
    """Проверка format-agent без неявной записи в work-folder.

    Phase A проверяет runtime source; его копирование в work-folder является
    отдельной Phase B preparation action (--prepare-format-agent). Финальная
    Phase B только проверяет подготовленную копию.
    """
    _ensure_skill_path()
    import bootstrap
    root = bootstrap._resolve_root()
    manifest = bootstrap.read_manifest(root)
    version = (manifest.get("active") or {}).get("python") if manifest else None
    src = os.path.join(root, version, "format-agent") if version else None
    dst = os.path.join(work, "format-agent-skill")

    if not src or not os.path.isdir(src):
        _line(_FAIL, "format-agent",
              "нет активного runtime source/версии — набор не готов")
        _line("ДЕЙСТВИЕ", "",
              "агент: запустите Bootstrap --rebuild — bootstrap.ps1 (Windows) / bootstrap.sh (Linux)")
        return

    ok, detail = bootstrap.verify_format_agent(src, ignore_pycache=True)
    if not ok:
        _line(_FAIL, "format-agent", "набор в runtime не сверен: %s" % detail)
        _line("ДЕЙСТВИЕ", "",
              "агент: запустите Bootstrap --rebuild — bootstrap.ps1 (Windows) / bootstrap.sh (Linux)")
        return

    if os.path.exists(dst):
        if not os.path.isdir(dst):
            _line(_FAIL, "format-agent",
                  "путь назначения существует, но не является каталогом: %s" % dst)
            _line("ДЕЙСТВИЕ", "", "агент: устранить конфликт пути вручную; пользовательские данные не перезаписывать")
            return
        ok, detail = bootstrap.verify_format_agent(dst, ignore_pycache=True)
        if ok:
            _line(_OK, "format-agent", "установлена в рабочей папке (%s)" % dst)
        else:
            _line(_FAIL, "format-agent",
                  "копия в рабочей папке повреждена/неполна: %s" % detail)
            _line("ДЕЙСТВИЕ", "",
                  "агент: устранить %s вручную или переименовать; скрипт не перезаписывает данные"
                  % dst)
        return

    if prepare:
        try:
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        except Exception as e:
            _line(_FAIL, "format-agent", "копирование не удалось: %s" % str(e)[:120])
            _line("ДЕЙСТВИЕ", "", "агент: проверить источник и права записи в рабочую папку")
            return
        ok, detail = bootstrap.verify_format_agent(dst, ignore_pycache=True)
        if not ok:
            _line(_FAIL, "format-agent", "копия не прошла сверку после копирования: %s" % detail)
            _line("ДЕЙСТВИЕ", "", "агент: устранить неполную копию вручную и повторить явную подготовку")
            return
        _line("ИСПРАВЛЕНО", "format-agent",
              "скопирован из проверенного runtime source в %s" % dst)
        return

    if require_work_copy:
        _line(_FAIL, "format-agent",
              "копия в рабочей папке не подготовлена: %s" % dst)
        _line("ДЕЙСТВИЕ", "",
              "агент: после Phase A/view выполнить scripts/preflight.py --work <workdir> --prepare-format-agent")
        return

    _line(_OK, "format-agent",
          "runtime source проверен; копирование в рабочую папку отложено до Phase B preparation",
          required=False)


BIZ_NAME = "_ТЗ_"          # бизнес-ТЗ: «Заказчик_ТЗ_{КОД}_V{ВЕРСИЯ}»
TECH_NAME = "Приложение к ТЗ "  # тех-ТЗ: «Приложение к ТЗ {КОД}_V{ВЕРСИЯ}»


def _sample_kind(name):
    if name.startswith("~$"):
        return None  # lock-файл Word
    if name.startswith(TECH_NAME):
        return "tech"
    if BIZ_NAME in name:
        return "biz"
    return "unknown"


def check_samples_layout(work, read_only=False):
    """Классификация образцов; read_only=True запрещает mkdir/move в финальном Phase B.

    Эталон:
    references/business/ — ТОЛЬКО бизнес-образцы, references/tech/ — ТОЛЬКО
    тех. Безопасность (PF-04):
      - обход ТОЛЬКО прямых файлов references/ + тех/business (без
        ненужных вложенных каталогов — они пропускаются с WARN, без
        переносов);
      - архивы/temp/stray-каталоги (~$, .tmp и т.п.) не трогаются;
      - авто-перенос ТОЛЬКО при точном совпадении имени-шаблона и ОТСУТСТВИИ
        коллизии — иначе [FAIL] (дубль, пользователь решает сам);
      - НЕ перезаписывает существующие файлы; originals сохранены (move,
        а не copy, но коллизия невозможна из-за проверок).
    """
    refs = os.path.join(work, "references")
    if not os.path.isdir(refs):
        return []
    biz = os.path.join(refs, "business")
    tech = os.path.join(refs, "tech")
    out = []
    moves = []  # (src, kind, dst_dir)

    # одиночные файлы в корне references/ — главный класс(удаления)
    for f in sorted(os.listdir(refs)):
        p = os.path.join(refs, f)
        if os.path.isdir(p):
            continue  # вложенные каталоги — см. ниже (WARN, не трогаем)
        kind = _sample_kind(f)
        if kind is None:
            continue  # lock-файл Word
        if kind == "unknown":
            out.append(_line(_WARN, "образцы",
                             "%s — не образец по шаблону имени; проверить" % f))
            continue
        dst = tech if kind == "tech" else biz
        moves.append((p, kind, dst))

    # вложенные каталоги — без переносов, только WARN (PF-04: файлы
    # из неизвестных вложенных директорий НЕ перемещаем)
    for d in sorted(os.listdir(refs)):
        p = os.path.join(refs, d)
        if not os.path.isdir(p):
            continue
        if d in ("business", "tech"):
            # содержимое подпапок: файлы чужих типов — безопасный авто-перенос
            # в правильную известную подпапку (та же защита от коллизий)
            for f in sorted(os.listdir(p)):
                fp = os.path.join(p, f)
                if not os.path.isfile(fp):
                    continue
                kind = _sample_kind(f)
                if kind in ("tech", "biz"):
                    wrong_cat = (d == "tech" and kind == "biz") or (d == "business" and kind == "tech")
                    if wrong_cat:
                        moves.append((fp, kind, tech if kind == "tech" else biz))
            continue
        out.append(_line(_WARN, "образцы",
                         "references/%s/ — вложенный каталог; не трогаю (файлы "
                         "внутри проверить вручную)" % d))

    if not moves:
        out.append(_line(_OK, "образцы",
                         "раскладка по типам чиста (references/business/ — "
                         "бизнес-ТЗ (сами ТЗ), references/tech/ — тех-ТЗ "
                         "(приложения к ТЗ))"))
        return out

    if read_only:
        out.append(_line(_FAIL, "образцы",
                         "раскладка требует подготовки (%d перенос(ов)); "
                         "финальный Phase B работает только на чтение" % len(moves)))
        return out

    os.makedirs(tech, exist_ok=True)
    os.makedirs(biz, exist_ok=True)
    for src, kind, dst in moves:
        dst_path = os.path.join(dst, os.path.basename(src))
        if os.path.exists(dst_path):
            out.append(_line(_FAIL, "образцы",
                             "%s: коллизия — %s уже существует; не перезаписываю; "
                             "перенести вручную или переименовать" % (src, dst_path)))
            continue
        try:
            shutil.move(src, dst_path)
        except Exception as e:
            out.append(_line(_FAIL, "образцы",
                             "%s: перенос не удался: %s" % (src, str(e)[:100])))
            continue
        out.append(_line(_FIXED, "образцы",
                         "%s → %s/ (%s)" % (os.path.basename(src),
                                             os.path.relpath(dst, work),
                                             "тех-ТЗ (приложение к ТЗ)" if kind == "tech" else "бизнес-ТЗ")))
    out.append(_line("ДЕЙСТВИЕ", "",
                     "образцы разложены: references/business/ — "
                     "бизнес-ТЗ (сами ТЗ), references/tech/ — тех-ТЗ "
                     "(приложения к ТЗ); переоценить список образцов "
                     "(Шаг 3) и перезапустить extract"))
    return out



def check_write(work):
    if not os.path.isdir(work):
        _line(_FAIL, "рабочая папка", "папка не существует: %s" % work)
        _line("ДЕЙСТВИЕ", "", "уточнить у пользователя путь к рабочей папке")
        return False
    try:
        with tempfile.NamedTemporaryFile(dir=work, prefix=".pf_", delete=True):
            pass
        _line(_OK, "рабочая папка", "доступна для записи: %s" % work)
        return True
    except OSError as e:
        _line(_FAIL, "рабочая папка", "не записывается: %s" % str(e)[:120])
        _line("ДЕЙСТВИЕ", "", "вопрос пользователю (права/путь)")
        return False


def _norm_dep_item(item):
    """Строки шаблона могут содержать двоеточие («pinned packages: …») —
    YAML парсит их как {key: value}; нормализуем обратно в строку."""
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        return ": ".join("%s: %s" % (k, v) for k, v in item.items()).strip()
    return str(item).strip()


def _load_dep_template(template_path=None):
    try:
        path, meta = _load_dep_template_full(template_path)
    except Exception:
        return (template_path or os.path.join(_SKILL_DIR, "references", "deps.template.ru.yaml")), set(), "шаблон не читается"
    names = {m["name"] for _s, m in meta}
    return path, names, None


def _load_dep_template_full(template_path=None):
    """Строгий парсер шаблона: (путь, [(секция, {name, required, platforms})])."""
    path = template_path or os.path.join(_SKILL_DIR, "references", "deps.template.ru.yaml")
    from yaml import safe_load
    with open(path, encoding="utf-8") as f:
        data = safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("шаблон не является словарём секций")
    entries = []
    seen = set()
    for section, items in data.items():
        if not isinstance(items, list):
            raise ValueError("секция %r не является списком записей" % section)
        for it in items:
            if isinstance(it, str):
                name = it.strip()
                if not name:
                    continue
                meta = {"name": name, "required": True, "platforms": None, "phase": "A"}
            elif isinstance(it, dict):
                name = str(it.get("name") or "").strip()
                if not name:
                    raise ValueError("запись секции %r без имени" % section)
                req = it.get("required", True)
                if not isinstance(req, bool):
                    raise ValueError("запись %r: required должен быть boolean" % name)
                plat = it.get("platforms")
                if plat is not None:
                    if not (isinstance(plat, list) and plat
                            and all(isinstance(x, str) and x.strip() for x in plat)):
                        raise ValueError("запись %r: platforms должен быть непустым списком строк" % name)
                    plat = [x.strip() for x in plat]
                phase = it.get("phase", "A")
                if phase not in ("A", "B"):
                    raise ValueError("запись %r: phase должен быть точно A или B, получено %r" % (name, phase))
                meta = {"name": name, "required": req, "platforms": plat, "phase": phase}
            else:
                raise ValueError("запись секции %r имеет неподдерживаемый тип" % section)
            if meta["name"] in seen:
                raise ValueError("дублирующаяся запись шаблона: %r" % meta["name"])
            seen.add(meta["name"])
            entries.append((section, meta))
    if not entries:
        raise ValueError("шаблон пуст — записей нет")
    return path, entries


_DEFAULT_READY = os.path.join(_SKILL_DIR, "references", "deps.yaml")

# Порядок — порядок в готовом файле; dispatch по имени записи.
def check_powershell():
    """powershell: доступен в PATH (powershell или pwsh). Только Win."""
    if _target() != "win-x64":
        _line(_NOT_APPLICABLE, "powershell", "не Windows (требуется PowerShell)", required=False)
        return
    for cand in ("powershell", "pwsh", "powershell.exe"):
        found = shutil.which(cand)
        if found:
            _line(_OK, "powershell", found)
            return
    _line(_WARN, "powershell", "не найден в PATH (powershell/pwsh)",
          required=False, user_message=False)
    _line("ДЕЙСТВИЕ", "", "агент: установить PowerShell (или выполнить проверки Windows вручную)")


def check_wscript():
    """wscript: системный wscript.exe (Win) — используется для автозапуска."""
    if _target() != "win-x64":
        _line(_NOT_APPLICABLE, "wscript", "не Windows (wscript.exe — только Win)", required=False)
        return
    found = shutil.which("wscript.exe") or shutil.which("wscript")
    if found:
        _line(_OK, "wscript", found)
    else:
        _line(_WARN, "wscript", "не найден в PATH",
              required=False, user_message=False)
        _line("ДЕЙСТВИЕ", "", "агент: проверить установку Windows Script Host")


def _parse_pinned_row(name):
    """«pinned packages: python-docx, PyYAML» → ["python-docx", "PyYAML"]."""
    _, _, tail = name.partition(":")
    return [p.strip() for p in tail.split(",") if p.strip()]


_READY_KEYS = {"name", "enabled", "required", "platforms", "id", "phase"}


def _load_ready_file(path):
    """Читает готовый файл — список (секция, имя, enabled, required, platforms, phase)."""
    try:
        from yaml import safe_load
        with open(path, encoding="utf-8") as f:
            data = safe_load(f)
    except Exception as e:
        return None, str(e)
    if not isinstance(data, dict):
        return None, "файл не похож на секции списка записей"
    rows = []
    seen = set()
    for section, items in data.items():
        if not isinstance(items, list):
            return None, "секция %r не является списком записей" % section
        for it in (items or []):
            if isinstance(it, dict):
                unknown = sorted(set(it) - _READY_KEYS)
                if unknown:
                    return None, ("секция %r: неизвестные ключи %s"
                                  % (section, ", ".join(unknown)))
                name = str(it.get("name") or "").strip()
                if not name:
                    return None, "секция %r: запись без имени" % section
                enabled_value = it.get("enabled", True)
                if isinstance(enabled_value, bool):
                    enabled = enabled_value
                elif isinstance(enabled_value, int) and enabled_value in (0, 1):
                    enabled = bool(enabled_value)
                elif isinstance(enabled_value, str):
                    normalized = enabled_value.strip().lower()
                    if normalized in ("true", "1", "yes", "да", "on"):
                        enabled = True
                    elif normalized in ("false", "0", "no", "нет", "off"):
                        enabled = False
                    else:
                        return None, ("некорректное значение enabled в секции %r, "
                                      "записи %r: %r (допустимы true/false)"
                                      % (section, name, enabled_value))
                else:
                    return None, ("некорректный тип enabled в секции %r, "
                                  "записи %r: %s (ожидается boolean)"
                                  % (section, name, type(enabled_value).__name__))
                required_value = it.get("required", True)
                if not isinstance(required_value, bool):
                    return None, ("некорректный тип required в секции %r, "
                                  "записи %r: %s (ожидается boolean)"
                                  % (section, name, type(required_value).__name__))
                required = required_value
                plat = it.get("platforms")
                if plat is not None:
                    if not (isinstance(plat, list) and plat
                            and all(isinstance(x, str) and x.strip() for x in plat)):
                        return None, ("секция %r, запись %r: platforms должен быть "
                                      "непустым списком строк" % (section, name))
                    plat = [x.strip() for x in plat]
                phase = it.get("phase", "A")
                if phase not in ("A", "B"):
                    return None, ("некорректная фаза в секции %r, записи %r: %r "
                                  "(допустимы A/B)" % (section, name, phase))
            else:
                name = _norm_dep_item(it)
                if not name:
                    continue
                enabled = True
                required = True
                plat = None
                phase = "A"
            if name in seen:
                return None, "дублирующаяся запись: %r" % name
            seen.add(name)
            rows.append((section, name, enabled, required, plat, phase))
    return rows, None


def check_deps(work, ready_path=None, template_path=None, dispatch=None,
               _ctx=None, phase="all"):
    """Обход записей готового файла (references/deps.yaml) — порядок файла =
    порядок проверок. enabled: false → [SKIP], ТОЛЬКО для необязательной
    записи (обязательная — [FAIL]). Записи вне шаблона → [FAIL]
    (version-consistency). Платформа не подходит → [NOT_APPLICABLE] (не
    блокер, не SKIP). Обязательные записи шаблона, отсутствующие в готовом
    файле, → [FAIL].

    phase ("A" | "B" | "all"): строка чужой фазы не диспетчеруется. В фазе A
    будущие (B) строки → [DEFERRED] (не SKIP/PASS, не блокер); в фазе B
    прошлые (A) строки пропускаются без зарегистрированного результата
    (standalone-режим; same-run handoff — --phase B --run-id)."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ready = ready_path or _DEFAULT_READY
    rows, err = _load_ready_file(ready)
    if err is not None:
        return [_line(_FAIL, "deps", "готовый файл не читается: %s" % str(err)[:120]),
                _line("ДЕЙСТВИЕ", "", "агент: пересоздать references/deps.yaml (gen_deps.py)")]
    try:
        _path, template_entries = _load_dep_template_full(template_path)
        template_meta = {m["name"]: m for _s, m in template_entries}
    except Exception as e:
        return [_line(_FAIL, "deps", "шаблон не читается: %s" % str(e)[:120]),
                _line("ДЕЙСТВИЕ", "", "агент: проверить references/deps.template.ru.yaml")]
    dispatch = dispatch or _deps_dispatch
    ctx = _ctx if _ctx is not None else {"runtime_py": None}
    ctx["phase"] = phase
    target = _target()
    out = []
    seen_names = set()
    deferred_rows = 0
    past_rows = 0
    for section, name, enabled, required, plat, ready_phase in rows:
        where = "[%s] %s" % (section, name)
        seen_names.add(name)
        tmpl = template_meta.get(name)
        if tmpl is None:
            out.append(_line(_FAIL, "deps",
                             "%s: не задана в шаблоне (version-consistency)" % where))
            out.append(_line("ДЕЙСТВИЕ", "", "агент: привести deps.yaml к шаблону"))
            continue
        tmpl_required = tmpl["required"]
        tmpl_platforms = tmpl["platforms"]
        tmpl_phase = tmpl.get("phase", "A")
        # required/platforms/phase ready-файла против шаблона — drift → FAIL.
        if (tmpl_required != required
                or (tmpl_platforms or None) != (plat or None)
                or tmpl_phase != ready_phase):
            out.append(_line(_FAIL, "deps",
                             "%s: required/platforms/phase рассинхронизировались с шаблоном "
                             "(шаблон: required=%s, platforms=%s, phase=%s; "
                             "файл: required=%s, platforms=%s, phase=%s)"
                             % (where, tmpl_required, tmpl_platforms, tmpl_phase,
                                required, plat, ready_phase)))
            out.append(_line("ДЕЙСТВИЕ", "", "агент: пересоздать references/deps.yaml (gen_deps.py)"))
            continue
        # отключение обязательной записи запрещено
        if not enabled and tmpl_required:
            out.append(_line(_FAIL, "deps",
                             "%s: обязательная запись отключена (enabled: false) — "
                             "запрещено" % where))
            out.append(_line("ДЕЙСТВИЕ", "", "агент: включить обязательную запись"))
            continue
        row_phase = tmpl.get("phase", "A")
        if phase != "all" and row_phase != phase:
            if phase == "A" and row_phase == "B":
                deferred_rows += 1
                out.append(_line(_DEFERRED, "deps",
                                 "%s: Phase B отложена (предстоит --phase B)" % where,
                                 required=False))
            else:
                # Прошлая Phase A в standalone --phase B: не диспетчеруем
                # и не регистрируем результат; same-run handoff — W06.
                past_rows += 1
            continue
        # Фазовый фильтр предшествует optional SKIP и platform N/A.
        if tmpl_platforms and target not in tmpl_platforms:
            out.append(_line(_NOT_APPLICABLE, "deps",
                             "%s: не применимо на %s (platforms=%s)"
                             % (where, target or "неизвестной платформе",
                                ",".join(tmpl_platforms)), required=False))
            continue
        if not enabled:
            out.append(_line(_SKIP, "deps", "%s: отключена" % where, required=False))
            continue
        try:
            result_start = len(_RESULTS)
            lines = dispatch(name, work, ctx)
            # Requiredness from deps.yaml applies to every concrete result emitted.
            for result in _RESULTS[result_start:]:
                result["required"] = bool(required)
            if lines:
                out.extend(lines)
        except Exception as e:
            out.append(_line(_FAIL, "deps", "%s: проверка не удалась: %s"
                             % (where, str(e)[:120])))
    if phase == "B" and past_rows:
        out.append(_line("ИНФОРМАЦИЯ", "deps",
                         "Phase A не выполняется в standalone --phase B "
                         "(standalone --phase B; handoff — --run-id): пропущено проверок: %d" % past_rows))
    # дрейф состава: обязательные записи шаблона ТЕКУЩЕЙ фазы, отсутствующие
    # в файле (Phase B строки в standalone --phase A не обязательны для
    # удовлетворения — они DEFERRED; Phase A строки в standalone --phase B
    # относятся к handoff W06 и не считаются обязательными)
    for _s, m in template_entries:
        row_phase = m.get("phase", "A")
        if phase != "all" and row_phase != phase:
            continue
        if m["required"] and m["name"] not in seen_names:
            out.append(_line(_FAIL, "deps",
                             "шаблонная обязательная запись отсутствует в "
                             "готовом файле: %s" % m["name"]))
            out.append(_line("ДЕЙСТВИЕ", "", "агент: пересоздать references/deps.yaml (gen_deps.py)"))
    return out



def _deps_dispatch(name, work, ctx):
    """Диспетчер по имени записи готового файла."""
    if name == "unica MCP plugin":
        return _check_unica_plugin_row(work)
    if name == "unica runtime (unica.exe)":
        return _check_unica_runtime_row(work)
    if name == "v8project.yaml (work folder)":
        return _check_unica_v8project_row(work)
    if name == "grilling":
        return _grilling_runtime_check()
    if name == "tz-1c-style":
        return _skill_check(name, work, read_only=ctx.get("phase") in ("A", "all"))
    if name == "tz-rezultat-hz":
        return _check_self_skill()
    if name == "tz-rezultat-hz bootstrap (python runtime)":
        py = _runtime_python_slice()
        ctx["runtime_py"] = py
        return []
    if name.startswith("pinned packages:"):
        packages = _parse_pinned_row(name)
        # pywin32 — ТОЛЬКО win-x64: на остальных платформах пакет фильтруется
        if _target() != "win-x64":
            packages = [p for p in packages
                        if str(p).strip().lower() != "pywin32"]
        py = ctx.get("runtime_py") or _runtime_python_slice()
        res = _pinned_probe_slice(py=py, packages=packages)
        ctx["runtime_py"] = res
        return []
    if name == "word COM":
        check_word_com()
        return []
    if name == "libreoffice":
        return check_libreoffice()
    if name == "powershell":
        check_powershell()
        return []
    if name == "wscript":
        check_wscript()
        return []
    return [_line(_FAIL, "deps", "неизвестная запись: %s" % name)]


def _check_renderer_verdict():
    """PF-11-2: итог рендеров. Ни один рабочий рендер (Word COM И
    LibreOffice) → FAIL — блокирует конвейер. Один рабочий — WARN больше
    не нужен: отсутствие одного рендера НЕ блокирует, если другой работает."""
    statuses = {}
    for r in _RESULTS:
        n = (r.get("name") or "").lower()
        if n in ("word com", "libreoffice"):
            statuses.setdefault(n, []).append(r.get("status"))
    def _word_status(statuses):
        return any(str(s).strip() == "OK" for s in statuses)
    word_ok = _word_status(statuses.get("word com", []))
    lo_ok = _word_status(statuses.get("libreoffice", []))
    if word_ok or lo_ok:
        word_was_checked = any(
            str(s).strip() != _NOT_APPLICABLE
            for s in statuses.get("word com", []))
        if not word_ok and word_was_checked:
            emit_user_message("word_unavailable")
        if not lo_ok:
            emit_user_message("libreoffice_unavailable")
        return
    _line(_FAIL, "рендер",
          "ни один рендер не работает: Word COM и LibreOffice отсутствуют/не рендерят",
          user_message="renderers_unavailable")
    _line("ДЕЙСТВИЕ", "",
          "агент: установить/исправить Word COM (Windows) или LibreOffice — до запуска шагов конвейера")


def check_projects(work):
    try:
        from yaml import safe_load
    except ImportError:
        _line(_FAIL, "проект", "PyYAML не установлен — обязательная "
              "зависимость конвейера")
        _line("ДЕЙСТВИЕ", "", "агент: запустите Bootstrap --rebuild")
        return
    # манифест рядом с work ИЛИ в work/projects/ (обе раскладки встречаются)
    path = next((p for p in (os.path.join(work, "projects.yaml"),
                             os.path.join(work, "projects", "projects.yaml"))
                 if os.path.exists(p)), None)
    if path is None:
        _line(_WARN, "проект", "манифеста нет — проект появится после разбора образцов (Шаг 3)")
        return
    if not os.path.exists(path):
        _line(_WARN, "проект", "манифеста нет — проект появится после разбора образцов (Шаг 3)")
        return
    try:
        with open(path, encoding="utf-8") as f:
            data = safe_load(f)
    except Exception as e:
        # PF-13: битый манифест — критическая ошибка конфигурации, не WARN
        _line(_FAIL, "проект", "манифест не читается (%s): %s" % (path, str(e)[:120]))
        _line("ДЕЙСТВИЕ", "", "агент: починить projects.yaml или пересоздать манифест")
        return
    if not isinstance(data, dict):
        _line(_FAIL, "проект", "манифест не является словарём: %s" % path)
        _line("ДЕЙСТВИЕ", "", "агент: починить projects.yaml")
        return
    projects = data.get("projects")
    if projects is None:
        _line(_WARN, "проект", "манифест пуст — проект появится после разбора образцов")
        return
    if not isinstance(projects, list):
        _line(_FAIL, "проект", "projects: должен быть списком записей в %s" % path)
        _line("ДЕЙСТВИЕ", "", "агент: починить projects.yaml")
        return
    if any(not isinstance(p, dict) for p in projects):
        bad = sum(1 for p in projects if not isinstance(p, dict))
        _line(_FAIL, "проект", "%d запис(и) projects не являются словарями в %s" % (bad, path))
        _line("ДЕЙСТВИЕ", "", "агент: починить projects.yaml")
        return
    names = [p.get("name") for p in projects if isinstance(p, dict) and p.get("name")]
    if not names:
        _line(_WARN, "проект", "манифест пуст — проект появится после разбора образцов")
    elif len(names) == 1:
        _line(_OK, "проект", "один в манифесте: «%s» → задать «Продолжаем проект %s?»" % (names[0], names[0]))
    else:
        _line(_OK, "проект", "несколько в манифесте: %s → показать перечень, выбрать с пользователем" % ", ".join(names))
    # Схема записи: name, customer, created, config{main,ext},
    # doc_type, pii_mode, sample_types — E-56-память проекта.
    # Неизвестные ключи → WARN (схема поплыла, как client/date).
    _KNOWN = {"name", "customer", "created", "config",
              "doc_type", "pii_mode", "sample_types"}
    # E-56: связка 1С и ответы пользователя живут в проекте, а не в
    # переписке; есть → НЕ переспрашивать ни в одной фазе. Мёртвый
    # путь связки → переспросить ОДИН раз (запись есть — папки нет).
    for p in projects:
        if not isinstance(p, dict):
            continue
        unknown = sorted(set(p) - _KNOWN)
        if unknown:
            _line(_WARN, "проект",
                  "«%s»: неизвестные ключи %s — привести к схеме (name, customer, "
                  "created, config{main,ext}, doc_type, pii_mode, sample_types)"
                  % (p.get("name"), ", ".join(unknown)))
        answers = [("doc_type", p.get("doc_type")), ("pii_mode", p.get("pii_mode"))]
        stated = [(k, v) for k, v in answers if v]
        if p.get("sample_types"):
            stated.append(("sample_types", ", ".join(map(str, p["sample_types"]))))
        if stated:
            _line(_OK, "проект", "«%s»: %s — НЕ переспрашивать"
                  % (p.get("name"), "; ".join("%s=%s" % kv for kv in stated)))
        cfg = p.get("config") or {}
        main, ext = cfg.get("main"), cfg.get("ext")
        if main or ext:
            missing = [v for v in (main, ext) if v and not os.path.isdir(v)]
            if missing:
                _line(_WARN, "связка 1С",
                      "проект «%s»: записана, но папки нет: %s → переспросить "
                      "ОДИН раз" % (p.get("name"), "; ".join(missing)))
            else:
                _line(_OK, "связка 1С",
                      "проект «%s»: ext=%s, main=%s (projects.yaml) — "
                      "НЕ переспрашивать" % (p.get("name"), ext, main))


def check_settings(work):
    """settings.yaml — пользовательские настройки (verify_report и др.).
    Нет файла → WARN с готовым содержимым; есть → печатаем состояние."""
    path = os.path.join(work, "settings.yaml")
    if not os.path.exists(path):
        return [_line(_WARN, "settings", "нет settings.yaml → создать в рабочей папке:"),
                _line("ДЕЙСТВИЕ", "", "записать: settings: { verify_report: off }")]
    try:
        from yaml import safe_load
        with open(path, encoding="utf-8") as f:
            data = safe_load(f) or {}
        st = data.get("settings") or {}
        return [_line(_OK, "settings", "verify_report=%s (отчёт_проверки.md %s)"
                      % (st.get("verify_report", "off"),
                         "пишется" if st.get("verify_report") else "не пишется"))]
    except Exception as e:
        return [_line(_WARN, "settings", "не читается: %s" % str(e)[:120])]


# Минимальный состав скиллов (учтено: PK на выпуск не вводим — версия/
# delivery-id у этих компонентов не предусмотрен; состав проверяется как
# «критические файлы присутствуют» + скелет SKILL.md (имя компонента в
# frontmatter). Частичная копия → FAIL, не «OK по SKILL.md».
_SKILL_REQUIRED_FILES = {
    "tz-1c-style": ("SKILL.md", "style-card.md"),
}


def _skill_check(name, work, extra_bases=None, bundle_dir=None, read_only=False):
    """Проверка состава установленного скилла.

    read_only=True запрещает развёртывание bundle в рабочую папку. Это режим
    Phase A/all: при отсутствии установки возвращается блокирующий результат.
    """
    if hasattr(sys.stdout, "reconfigure"):
        # печать «→» при разворачивании из bundle падает в cp1251-пайп
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if extra_bases:
        bases = list(extra_bases)  # изоляция теста: искать ТОЛЬКО в поданных базах
    else:
        home = os.path.expanduser("~")
        bases = [os.path.join(work, ".zcode", "skills"),
                 os.path.join(home, ".zcode", "skills"),
                 os.path.join(home, ".agents", "skills")]
    if bundle_dir is None:
        bundle_dir = os.path.join(_SKILL_DIR, "bundle")
    out = []
    skill_dir = next((os.path.join(b, name) for b in bases
                      if os.path.isfile(os.path.join(b, name, "SKILL.md"))), None)
    if skill_dir:
        required = _SKILL_REQUIRED_FILES.get(name, ("SKILL.md",))
        missing = [r for r in required
                   if not os.path.isfile(os.path.join(skill_dir, r))]
        if missing:
            out.append(_line(_FAIL, "skills",
                             "%s: неполная копия (нет: %s) — %s"
                             % (name, ", ".join(missing), skill_dir)))
            out.append(_line("ДЕЙСТВИЕ", "",
                             "агент: переустановить полный набор скилла %s (%s)"
                             % (name, ", ".join(required))))
            return out
        out.append(_line(_OK, "skills", "%s: %s" % (name, skill_dir)))
        return out
    src = os.path.join(bundle_dir, name)
    if os.path.isdir(src):
        if read_only:
            out.append(_line(_FAIL, "skills",
                             "%s: доступен в bundle, но не установлен; "
                             "Phase A не разворачивает файлы в рабочую папку" % name))
            out.append(_line("ДЕЙСТВИЕ", "",
                             "агент: выполнить установку скилла отдельным шагом до повторного Preflight"))
            return out
        try:
            dst = os.path.join(bases[0], name)
            shutil.copytree(src, dst)
            required = _SKILL_REQUIRED_FILES.get(name, ("SKILL.md",))
            bad = [r for r in required
                   if not os.path.isfile(os.path.join(dst, r))]
            if bad:
                out.append(_line(_FAIL, "skills",
                                 "%s: bundle-копия не прошла проверку (нет: %s)" % (name, ", ".join(bad))))
                return out
            out.append(_line("ИСПРАВЛЕНО", "skills",
                             "%s: развёрнут из bundle → %s" % (name, dst)))
        except Exception as e:
            out.append(_line(_FAIL, "skills",
                             "%s: копирование из bundle не удалось: %s"
                             % (name, str(e)[:120])))
            out.append(_line("ДЕЙСТВИЕ", "",
                             "агент: скопировать %s → %s вручную" % (src, bases[0])))
        return out
    out.append(_line(_FAIL, "skills",
                     "%s: не найден ни в одной установке (.zcode/skills, "
                     "~/.zcode/skills, ~/.agents/skills) и нет в bundle" % name))
    out.append(_line("ДЕЙСТВИЕ", "",
                     "агент: установить скилл %s (папкой в .zcode/skills или "
                     "~/.agents/skills) до Шага 2" % name))
    return out


def _grilling_runtime_check():
    """Grilling — компонент рантайма Bootstrap (единый источник правды:
    bootstrap.py — НЕ поиск каталога «grilling» в установках навыков).

    Состав grilling проверяется через bootstrap.grilling_verdict() по
    манифесту: active.python выбирает версионный каталог, статус — через
    verify_grilling (состав + контент-хэш, пин). Foreign-копия grilling/
    в .zcode/skills или ~/.agents/skills НИКОГДА не считается активным
    рантаймом (PF-08).

    Режимы установки (install.mode манифеста):
      full        → ok/fail (компонент обязателен: fail — блок);
      no-grilling → явный отказ → warn;
      unknown      → манифест прежнего формата → warn (неизвестный комплект).
    """
    _ensure_skill_path()
    import bootstrap
    try:
        root = bootstrap._resolve_root()
        m = bootstrap.read_manifest(root)
        severity, detail = bootstrap.grilling_verdict(root, m)
    except Exception as e:
        _line(_FAIL, "grilling", "проверка рантайма не удалась: %s" % str(e)[:120])
        _line("ДЕЙСТВИЕ", "", "агент: запустите Bootstrap (bootstrap.ps1/.sh)")
        return []
    if severity == "ok":
        return [_line(_OK, "grilling", "рантайм Bootstrap: %s" % detail)]
    if severity == "fail":
        return [_line(_FAIL, "grilling", detail),
                _line("ДЕЙСТВИЕ", "", "агент: компонент grilling полного комплекта отсутствует/повреждён — запустите Bootstrap --rebuild")]
    return [_line(_WARN, "grilling", detail),
            _line("ДЕЙСТВИЕ", "", "агент: grilling недоступен — самопроверка Шага 2 (прожарка) невозможна; аналитика упрощена")]


def check_skills(work, extra_bases=None, bundle_dir=None):
    """Скиллы, от которых конвейер зависит ЖЁСТКО. Unica — MCP-плагин:
    диагностируется отдельно в check_unica (кэш, рантайм, сеть, handshake).

    grilling — компонент рантайма Bootstrap (см. _grilling_runtime_check);
    tz-1c-style — скилл из bundle (авто-развёртывание в рабочую папку).
    """
    out = []
    out.extend(_grilling_runtime_check())
    out.extend(_skill_check("tz-1c-style", work, extra_bases=extra_bases,
                            bundle_dir=bundle_dir))
    return out


def _check_self_skill(skill_dir=None):
    """tz-rezultat-hz: скилл сам присутствует (PF-10: минимальный состав)."""
    d = skill_dir or _SKILL_DIR
    required = ("SKILL.md", "scripts/preflight.py")
    missing = [r for r in required
               if not os.path.isfile(os.path.join(d, r))]
    if not missing:
        _line(_OK, "skills", "tz-rezultat-hz: %s" % d)
        return []
    _line(_FAIL, "skills", "tz-rezultat-hz: неполный состав (нет: %s) — %s"
          % (", ".join(missing), d))
    _line("ДЕЙСТВИЕ", "", "агент: переустановить скилл tz-rezultat-hz")
    return []


# --- Unica (MCP-плагин): диагностика кэша, рантайма, сети, handshake ------
# Пути кэша — механика окружения (не признаки образцов), хардкод допустим;
# версии и состав артефактов — ТОЛЬКО из runtime-manifest.json (не из памяти).

_UNICA_PLUGIN_BASE = os.path.join("~", ".zcode", "cli", "plugins", "cache", "unica", "unica")
_UNICA_RUNTIME_BASE = os.path.join("~", ".zcode", "cli", "plugins", "data", "unica@unica", "runtimes")

_UNICA_VERSION_RE = re.compile(r"unica[\\/](\d+\.\d+\.\d+)")


def _unica_config_path(config_path=None):
    """config.json клиента ZCode: либо явная инъекция, либо дефолт."""
    return os.path.expanduser(config_path or os.path.join("~", ".zcode", "cli", "config.json"))


def _unica_mcp_server(config_path=None):
    """mcp.servers.unica из config.json клиента (dict) или None."""
    try:
        with open(_unica_config_path(config_path), encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:
        return None
    mcp = cfg.get("mcp") if isinstance(cfg, dict) else None
    servers = mcp.get("servers") if isinstance(mcp, dict) else None
    srv = servers.get("unica") if isinstance(servers, dict) else None
    return srv if isinstance(srv, dict) else None


def _unica_declared_version(config_path=None):
    """Заявленная версия плагина из config.json: enabledPlugins["unica@unica"]
    (dict-запись с версией), иначе версия из mcp.servers.unica.command.
    None — источник не читается/не содержит версии."""
    try:
        with open(_unica_config_path(config_path), encoding="utf-8") as f:
            cfg = json.load(f)
        plugins = cfg.get("plugins") if isinstance(cfg, dict) else None
        enabled = plugins.get("enabledPlugins") if isinstance(plugins, dict) else None
        if isinstance(enabled, dict):
            ent = enabled.get("unica@unica")
            if isinstance(ent, dict) and ent.get("version"):
                return str(ent["version"])
    except Exception:
        pass
    srv = _unica_mcp_server(config_path)
    if srv:
        command = srv.get("command")
        if isinstance(command, str):
            m = _UNICA_VERSION_RE.search(command)
            if m:
                return m.group(1)
    return None


def _unica_runtime_base(config_path=None):
    """Эффективный runtime cache root: из env mcp.servers.unica.env
    (UNICA_RUNTIME_CACHE_DIR) — тот же источник, что используется MCP-запуском,
    иначе дефолт ~/.zcode/cli/plugins/data/unica@unica/runtimes."""
    srv = _unica_mcp_server(config_path)
    if srv:
        env = srv.get("env") if isinstance(srv, dict) else None
        if isinstance(env, dict):
            value = env.get("UNICA_RUNTIME_CACHE_DIR")
            if isinstance(value, str) and value.strip():
                return os.path.expanduser(value.strip())
    return os.path.expanduser(_UNICA_RUNTIME_BASE)


def _unica_mcp_command(config_path=None):
    """mcp.servers.unica.command из config.json (абсолютный путь) или None."""
    srv = _unica_mcp_server(config_path)
    if not srv:
        return None
    command = srv.get("command")
    if not isinstance(command, str) or not command.strip():
        return None
    return os.path.expanduser(command.strip())


def _unica_runtime_root_evidence(runtime_base, config_path=None):
    """Доказательство согласованности runtime root: MCP command лежит под
    эффективным runtime root. Возвращает (status, text) или None, если невозможно
    проверить (command отсутствует — link-check его отловит)."""
    command = _unica_mcp_command(config_path)
    if not command:
        return None
    rbase = os.path.normpath(os.path.abspath(os.path.expanduser(runtime_base)))
    cmd = os.path.normpath(os.path.abspath(command))
    prefix = rbase + os.sep
    try:
        if cmd == rbase or cmd.lower().startswith(prefix.lower()):
            return (_OK, "runtime root согласован с mcp.servers.unica: %s" % rbase)
    except Exception:
        pass
    return (_WARN,
            "MCP command не лежит под эффективным runtime root: %s (root: %s)" % (cmd, rbase))


def _unica_target():
    """Платформенный таргет артефактов рантайма (win-x64 | linux-x64 | darwin-arm64).

    Windows: только x64-архитектура (AMD64/x86_64) — остальные (ARM64 и
    неизвестные) не классифицируются как win-x64."""
    import platform
    sysname, machine = platform.system(), platform.machine()
    if sysname == "Windows" and machine in ("AMD64", "x86_64"):
        return "win-x64"
    if sysname == "Linux":
        return "linux-x64" if machine in ("x86_64", "AMD64") else None
    if sysname == "Darwin":
        return "darwin-arm64" if machine == "arm64" else None
    return None


def _unica_plugin_root(plugin_base=None, declared_version=None,
                       config_path=None):
    """Кэш плагина + runtime-manifest.json. Выбор версии — по заявленной
    версии из config.json (enabledPlugins/mcp command), НЕ по максимальному
    имени каталога; инъекция (тесты с подменённым кэшем без своего
    config.json) сохраняет прежний fallback. Возвращает (plugin_root,
    manifest_dict); (None, None) — кэша нет/версия не найдена."""
    base = os.path.expanduser(plugin_base or _UNICA_PLUGIN_BASE)
    if not os.path.isdir(base):
        return None, None
    versions = [d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))]
    if not versions:
        return None, None

    if plugin_base is None and declared_version is None:
        declared_version = _unica_declared_version(config_path)
    if declared_version:
        if declared_version not in versions:
            # заявленная версия отсутствует в кэше — выбирать по макс. имени запрещено
            return None, None
        root = os.path.join(base, declared_version)
    elif plugin_base is None:
        # продовый путь без заявленной версии (config не читается/не содержит
        # версии) — выбор по макс. имени запрещён
        return None, None
    else:
        # инъекция в тестах: каталог кэша подменён, версия не заявлена
        def _verkey(v):
            return [int(x) for x in v.split(".") if x.isdigit()] or [0]
        versions.sort(key=_verkey)
        root = os.path.join(base, versions[-1])
    mpath = os.path.join(root, "runtime-manifest.json")
    if not os.path.isfile(mpath):
        return root, None
    try:
        with open(mpath, encoding="utf-8") as f:
            return root, json.load(f)
    except Exception:
        return root, None


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_PROXY_HOST_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$")


def _proxy_host_port(proxy):
    """Парсит ProxyServer/env-значение → (host, port).
    Форматы: host:port, http=host:port, http=host:port;https=host:port,
    scheme://host:port. Хост есть, порт отсутствует/невалиден — (host, 443).
    Хост не определился — значения-заглушки, пригодные для TCP-пробы."""
    if not proxy:
        return "127.0.0.1", 443
    p = proxy.strip()
    m_scheme = re.match(r"^[a-zA-Z][\w+.-]*://", p)
    if m_scheme:
        p = p[m_scheme.end():]
    first = p.split(";", 1)[0].strip()
    m = re.match(r"^[a-zA-Z][\w+.-]*=", first)
    if m:
        first = first[m.end():].strip()
    if not first:
        return "127.0.0.1", 443
    host, sep, port = first.rpartition(":")
    host = host.strip()
    if not sep:
        return (first, 443) if _PROXY_HOST_RE.match(first) else ("127.0.0.1", 443)
    if not host or not _PROXY_HOST_RE.match(host):
        return "127.0.0.1", 443
    try:
        port = int(port.strip().split("/")[0])
    except (ValueError, AttributeError):
        return host, 443
    return host, port


def _proxy_scheme(value):
    """Схема прокси из значения (env/реестр): http/https/socks5/socks4 и т.п.
    Registry-формат `http=host:port` распознаётся так же, как `http://host:port`.
    Неизвестная/отсутствующая схема — «http» (дефолт)."""
    if not value:
        return "http"
    v = value.strip()
    m = re.match(r"^([a-zA-Z][\w+.-]*)://", v)
    if m:
        return m.group(1).lower()
    m = re.match(r"^([a-zA-Z][\w+.-]*)=", v)
    if m:
        return m.group(1).lower()
    return "http"


def _check_unica_network(timeout=8):
    """Сеть/прокси: прямой HTTPS → при падении поиск прокси (env, реестр
    Windows) → тест прокси. Возвращает (proxy_url_or_None, [строки отчёта]).
    proxy возвращается, если он найден и TCP-достижим (bootstrap докачает
    через него даже если urllib-тест не подтвердил TLS)."""
    lines = []
    probe = "https://github.com"
    try:
        urllib.request.urlopen(probe, timeout=timeout)
        lines.append(_line(_OK, "Unica network", "прямой HTTPS работает — прокси не нужен"))
        return None, lines
    except Exception as e:
        # В3: прямой HTTPS при рабочем прокси — НЕ блокер (handshake через
        # прокси достаточен для Юники); FAIL вводил в заблуждение
        lines.append(_line(_WARN, "Unica network",
                           "прямой HTTPS заблокирован (не блокер, если handshake через прокси): %s" % str(e)[:60]))
    proxy, src = None, None
    for var in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        v = os.environ.get(var)
        if v:
            proxy, src = v, "env %s" % var
            break
    if proxy is None:
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
            ps = winreg.QueryValueEx(k, "ProxyServer")[0]
            if ps:
                proxy, src = ps, "реестр ProxyServer"
        except Exception:
            pass
    if proxy is None:
        lines.append(_line(_FAIL, "Unica network", "прокси не найден (env и реестр)"))
        return None, lines
    scheme = _proxy_scheme(proxy)
    host, port = _proxy_host_port(proxy)
    proxy_url = scheme + "://" + host + ":" + str(port)
    tcp_ok = False
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s.close()
        tcp_ok = True
    except Exception:
        pass
    https_ok = False
    if scheme in ("http", "https"):
        # urllib поддерживает только http/https; для socks — TCP-check only.
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler(
                {"http": proxy_url, "https": proxy_url}))
            op.open(probe, timeout=timeout)
            https_ok = True
        except Exception:
            pass
    if https_ok:
        lines.append(_line(_OK, "Unica network", "прокси жив: %s (%s)" % (proxy_url, src)))
    elif tcp_ok:
        if scheme in ("http", "https"):
            detail = "прокси TCP-достижим, TLS не подтверждён: %s (%s)" % (proxy_url, src)
        else:
            detail = "прокси TCP-достижим (TLS не проверялся для %s-схемы): %s (%s)" % (scheme, proxy_url, src)
        lines.append(_line(_WARN, "Unica network", detail))
    else:
        # Прокси не отвечает даже по TCP — состояние СРЕДЫ, не блокер:
        # шаблон ТЗ строится из локальных образцов, сеть нужна только
        # для докачки рантайма Unica (отдельный шаг со своим отчётом).
        lines.append(_line(_WARN, "Unica network",
                           "прокси недоступен: %s (%s) — не блокер для сборки "
                           "шаблона" % (proxy_url, src)))
        return None, lines
    return proxy_url, lines


def _unica_bootstrap(plugin_root, target):
    exe = "unica-bootstrap.exe" if target == "win-x64" else "unica-bootstrap"
    return os.path.join(plugin_root, "bootstrap", "bin", target, exe)


_UNICA_PREFETCH_DIAGNOSTIC = ""


def _unica_prefetch(plugin_root, target, proxy, timeout=300):
    """Докачка рантайма через bootstrap; сохраняет ограниченную диагностику."""
    global _UNICA_PREFETCH_DIAGNOSTIC
    _UNICA_PREFETCH_DIAGNOSTIC = ""
    boot = _unica_bootstrap(plugin_root, target)
    if not os.path.isfile(boot):
        _UNICA_PREFETCH_DIAGNOSTIC = "bootstrap executable отсутствует: %s" % boot
        return False
    env = dict(os.environ)
    if proxy:
        for k in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
            env[k] = proxy
    try:
        r = subprocess.run([boot, "prefetch", "--plugin-root", plugin_root],
                           capture_output=True, timeout=timeout, env=env)
        chunks = []
        for label, value in (("stdout", r.stdout), ("stderr", r.stderr)):
            if value:
                if isinstance(value, bytes):
                    value = value.decode("utf-8", "replace")
                chunks.append("%s: %s" % (label, str(value).strip()))
        diagnostic = "\n".join(chunks)
        diagnostic = re.sub(r"(?i)(https?://)[^/@\s]+@", r"\1***@", diagnostic)
        _UNICA_PREFETCH_DIAGNOSTIC = diagnostic[-1600:]
        if not _UNICA_PREFETCH_DIAGNOSTIC:
            _UNICA_PREFETCH_DIAGNOSTIC = "bootstrap exit code=%s" % r.returncode
        return r.returncode == 0
    except subprocess.TimeoutExpired as e:
        _UNICA_PREFETCH_DIAGNOSTIC = "bootstrap prefetch timeout after %s seconds" % timeout
        partial = e.stderr or e.stdout
        if partial:
            if isinstance(partial, bytes):
                partial = partial.decode("utf-8", "replace")
            _UNICA_PREFETCH_DIAGNOSTIC += ": " + str(partial)[-1200:]
        return False
    except Exception as e:
        _UNICA_PREFETCH_DIAGNOSTIC = "%s: %s" % (type(e).__name__, str(e)[:1200])
        return False


def _run_bootstrap_proc(args, cwd=None):
    """Popen с гарантией освобождения: finally — закрытие stdin
    (BrokenPipeError-guard), terminate(), wait(timeout=5), kill()-fallback.
    Возвращает контекстный менеджер, дающий proc."""
    @contextlib.contextmanager
    def _ctx():
        proc = subprocess.Popen(args, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, cwd=cwd)
        try:
            yield proc
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            try:
                proc.terminate()
            except Exception:
                pass
            try:
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=5)
                except Exception:
                    pass
    return _ctx()


def _proc_write(proc, text):
    """Пишет в stdin с guard на BrokenPipeError. Возвращает True при успехе."""
    try:
        proc.stdin.write((text + chr(10)).encode("utf-8"))
        proc.stdin.flush()
        return True
    except BrokenPipeError:
        return False
    except Exception:
        return False


def _check_unica_handshake(plugin_root, target, timeout=45):
    """Живой handshake MCP-сервера: bootstrap run + initialize (таймаут,
    preflight не должен вешаться). Возвращает [строки отчёта]."""
    boot = _unica_bootstrap(plugin_root, target)
    if not os.path.isfile(boot):
        return [_line(_FAIL, "Unica handshake", "bootstrap-бинарник отсутствует")]
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                 "clientInfo": {"name": "preflight", "version": "1.0"}}})
    try:
        import threading
        first = []

        def _read(proc):
            line = proc.stdout.readline()
            if line:
                first.append(line)

        with _run_bootstrap_proc([boot, "run", "--plugin-root", plugin_root]) as proc:
            if not _proc_write(proc, req):
                return [_line(_FAIL, "Unica handshake", "запуск не удался: stdin закрыт")]
            t = threading.Thread(target=_read, args=(proc,), daemon=True)
            t.start()
            t.join(timeout=timeout)
        if first:
            try:
                resp = json.loads(first[0].decode("utf-8"))
                si = (resp.get("result") or {}).get("serverInfo")
                if si:
                    return [_line(_OK, "Unica handshake",
                                  "initialize OK: %s v%s" % (si.get("name"), si.get("version")))]
                return [_line(_FAIL, "Unica handshake", "ответ без serverInfo")]
            except Exception as e:
                return [_line(_FAIL, "Unica handshake", "ответ не распарсен: %s" % str(e)[:80])]
        return [_line(_FAIL, "Unica handshake", "нет ответа за %d с" % timeout)]
    except Exception as e:
        return [_line(_FAIL, "Unica handshake", "запуск не удался: %s" % str(e)[:80])]


def _unica_index_verdict(msg):
    """Вердикт по ответу живого вызова Unica (переиспользуется как вердикт
    прогрева, unica-live-session-warmup §4). Готовность — только OK:
    OK — валидный результат (индекс готов); FAIL — ошибка RPC / isError /
    invalid_state (невалидный v8project.yaml); WORKING — асинхронный ответ
    (taskId), индекс НЕ готов — агент опрашивает unica_task_result с бэкоффом
    вариант C (retryAfterMs 1-30 с, fallback 2/4/8/16/30 с, ≤20 опросов / ≤5 мин);
    WARN — пустая/неоднозначная сигнатура (не готов)."""
    if "error" in msg:
        return ("FAIL",
                "проба вернула ошибку: %s" % json.dumps(msg["error"], ensure_ascii=False)[:120])
    result = msg.get("result") or {}
    if not isinstance(result, dict):
        result = {}
    if result.get("isError"):
        txt2 = " ".join(c.get("text", "") for c in (result.get("content") or [])
                        if isinstance(c, dict))
        return ("FAIL", "проба вернула isError: %s" % txt2[:120])
    txt = ""
    for c in (result.get("content", []) or []):
        if isinstance(c, dict):
            txt += c.get("text", "")
    if "invalid_state" in txt or "is present but invalid" in txt:
        return ("FAIL", "конфигурация проекта невалидна (invalid_state)")
    # асинхронный ответ «working» (taskId) — НЕ готовность: индекс строится
    # в RAM живой сессии; агент опрашивает unica_task_result (бэкофф вариант C)
    sc = result.get("structuredContent")
    if isinstance(sc, dict) and (sc.get("status") == "working"
                                 or ("taskId" in sc and "result" not in sc
                                     and sc.get("status") in (None, "working"))):
        return ("WORKING",
                "асинхронный ответ (taskId %s) — индекс формируется; "
                "опросить unica_task_result" % sc.get("taskId", "?"))
    if txt.strip().lower().startswith("working"):
        return ("WORKING",
                "асинхронный ответ «working» — индекс формируется; "
                "опросить unica_task_result")
    if not txt.strip() and sc is None:
        # пустая сигнатура — не факт готовности, но и не ошибка: INCOMPLETE-сигнал
        return ("WARN", "проба ответила пустой сигнатурой — индекс, вероятно, не готов")
    return ("OK", "")


# ---- W09: первый вызов индексации и native task wait (бэкофф вариант C) ----
# Контракт — unica-initial-setup-process W09/Стадия 8:
# первый живой unica.search пришёл (и должен прийти) ТОЛЬКО после успешного
# final read-only Phase B; polling сохраняется исходный taskId;
# retryAfterMs-first (1-30 с), fallback 2/4/8/16/30 с (потолок 30 с);
# не более 20 опросов и 5 мин общего ожидания; waitMs native task-result
# не более 7000 мс; cancellation и provider_absent — незамедлительная остановка.
# Ничего не выдумывает о формате ответа: детекция терпима, точные поля
# ответа не хватает без живой сессии — это INCOMPLETE риск, не PASS.
UNICA_WAIT_MAX_POLLS = 20
UNICA_WAIT_MAX_TOTAL_MS = 300_000
UNICA_WAIT_MAX_WAIT_MS = 7000
UNICA_WAIT_MIN_DELAY_SECONDS = 1
UNICA_WAIT_MAX_DELAY_SECONDS = 30
UNICA_WAIT_FALLBACK_DELAYS = (2, 4, 8, 16, 30)


def _unica_payload_walk(payload, _depth=0, _seen=None):
    """Глубокое обход по вложенному payload: yield (key, value) для каждого
    элемента dict/список/скаляра (ограниченная глубина против циклов)."""
    if _seen is None:
        _seen = set()
    if _depth > 12:
        return
    if isinstance(payload, dict):
        if id(payload) in _seen:
            return
        _seen.add(id(payload))
        for k, v in payload.items():
            yield k, v
            yield from _unica_payload_walk(v, _depth + 1, _seen)
    elif isinstance(payload, list):
        if id(payload) in _seen:
            return
        _seen.add(id(payload))
        for v in payload:
            yield from _unica_payload_walk(v, _depth + 1, _seen)


def _unica_task_id_from(payload):
    """Ищет исходный taskId в payload (любое вложение, structuredContent/content/text).
    Возвращает строку taskId или None."""
    if not isinstance(payload, dict):
        return None
    for key, value in _unica_payload_walk(payload):
        if isinstance(key, str) and key == "taskId" and isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _unica_retry_after_ms_from(payload):
    """Ищет retryAfterMs (любой регистр/эквивалент) в любом месте ответа.
    Возвращает положительное число мс или None."""
    if not isinstance(payload, dict):
        return None
    for key, value in _unica_payload_walk(payload):
        if isinstance(key, str) and key.lower() in ("retryafterms", "retry_after_ms",
                                                     "retryaftertimems", "retryaftermilliseconds"):
            try:
                ms = float(value)
            except (TypeError, ValueError):
                continue
            if ms > 0:
                return ms
    return None


def _unica_wait_delay_ms(payload, poll_index):
    """retryAfterMs-first: 1-30 с; иначе fallback 2/4/8/16/30 с (потолок 30)."""
    hint = _unica_retry_after_ms_from(payload)
    if hint is not None:
        sec = max(UNICA_WAIT_MIN_DELAY_SECONDS,
                  min(UNICA_WAIT_MAX_DELAY_SECONDS, hint / 1000.0))
        return int(sec * 1000)
    idx = min(max(int(poll_index), 0), len(UNICA_WAIT_FALLBACK_DELAYS) - 1)
    return UNICA_WAIT_FALLBACK_DELAYS[idx] * 1000


def _unica_wait_is_error(payload):
    """True только для явной ошибки transport/task."""
    if not isinstance(payload, dict):
        return False
    for key, value in _unica_payload_walk(payload):
        if isinstance(key, str) and key.lower() == "error" and value:
            return True
        if isinstance(key, str) and key.lower() == "iserror" and value is True:
            return True
        if isinstance(key, str) and key.lower() in ("status", "state") and isinstance(value, str):
            if value.strip().lower() in ("failed", "error", "errored", "cancelled", "canceled"):
                return True
    return False


def _unica_wait_result_present(payload):
    """Признак завершения по terminal status; ok:true — только transport success."""
    if not isinstance(payload, dict) or _unica_wait_is_error(payload):
        return False
    states = []
    for key, value in _unica_payload_walk(payload):
        if isinstance(key, str) and key.lower() in ("status", "state") and isinstance(value, str):
            states.append(value.strip().lower())
    # Pending state takes precedence over an outer MCP ok:true wrapper.
    if any(v in ("working", "pending", "indexing", "running") for v in states):
        return False
    return any(v in ("done", "complete", "completed", "finished", "ok", "success", "succeeded")
               for v in states)


def _unica_wait_is_pending(payload):
    """True, если ответ явно описывает ожидание (dependencyPending/indexing/
    work.status=working / taskId без результата)."""
    if not isinstance(payload, dict):
        return False
    for key, value in _unica_payload_walk(payload):
        if isinstance(value, str):
            low = value.lower()
            if "dependencypending" in low or "indexing" in low or "provider_absent" in low:
                return True
            if low.strip() == "working" or low.startswith("working:"):
                return True
        if isinstance(key, str) and key.lower() in ("status", "state", "work") and isinstance(value, str):
            if value.lower() in ("working", "pending", "indexing", "running"):
                return True
    if _unica_task_id_from(payload) and not _unica_wait_result_present(payload):
        return True
    return False


def _unica_wait_is_provider_absent(payload):
    """True, если ответ явно сообщает provider_absent."""
    if not isinstance(payload, dict):
        return False
    for _k, value in _unica_payload_walk(payload):
        if isinstance(value, str) and "provider_absent" in value.lower():
            return True
    return False


def _unica_wait_is_search_retry(payload):
    """dependencyPending/indexing без taskId требует повторить search после паузы."""
    if not isinstance(payload, dict):
        return False
    for _key, value in _unica_payload_walk(payload):
        if isinstance(value, str):
            low = value.strip().lower()
            if "dependencypending" in low or low == "indexing" or low.startswith("indexing:"):
                return True
    return False


def _unica_wait_decision(polls_done, elapsed_ms, payload, cancelled=False,
                         expected_task_id=None):
    """Решение следующего шага ожидания (W09).

    expected_task_id — исходный taskId первого async-ответа. Если poll-ответ
    его не повторяет, возвращается исходный ID; другой ID блокирует polling.
    Ожидание никогда само по себе не означает readiness.
    """
    actual_task_id = _unica_task_id_from(payload)
    if cancelled:
        return {"action": "stop", "reason": "cancellation", "delay_ms": 0,
                "task_id": expected_task_id or actual_task_id}
    if _unica_wait_is_provider_absent(payload):
        return {"action": "stop", "reason": "provider_absent", "delay_ms": 0,
                "task_id": expected_task_id or actual_task_id}
    if _unica_wait_is_error(payload):
        return {"action": "stop", "reason": "task_error", "delay_ms": 0,
                "task_id": expected_task_id or actual_task_id}

    if expected_task_id is not None:
        expected = str(expected_task_id).strip()
        if not expected:
            return {"action": "stop", "reason": "invalid_expected_task_id",
                    "delay_ms": 0, "task_id": None}
        if actual_task_id is not None and actual_task_id != expected:
            return {"action": "stop", "reason": "task_id_mismatch",
                    "delay_ms": 0, "task_id": expected}
        task_id = expected
    else:
        task_id = actual_task_id

    # Успех на последнем разрешённом poll должен быть принят; ok:true без
    # terminal status не считается завершённым task.
    if _unica_wait_result_present(payload):
        return {"action": "stop", "reason": "result_present",
                "delay_ms": 0, "task_id": task_id}
    if polls_done >= UNICA_WAIT_MAX_POLLS:
        return {"action": "stop", "reason": "max_polls_reached",
                "delay_ms": 0, "task_id": task_id}
    if elapsed_ms >= UNICA_WAIT_MAX_TOTAL_MS:
        return {"action": "stop", "reason": "max_total_wait_reached",
                "delay_ms": 0, "task_id": task_id}
    if not _unica_wait_is_pending(payload):
        return {"action": "stop", "reason": "not_pending",
                "delay_ms": 0, "task_id": task_id}
    if task_id is None and not _unica_wait_is_search_retry(payload):
        return {"action": "stop", "reason": "missing_task_id",
                "delay_ms": 0, "task_id": None}
    return {"action": "wait", "reason": "pending",
            "mode": "task_poll" if task_id else "search_retry",
            "delay_ms": _unica_wait_delay_ms(payload, polls_done),
            "task_id": task_id}


def _unica_wait_native_wait_ms(payload, poll_index):
    """Bounded waitMs для native task-result (≤7000 мс)."""
    delay = _unica_wait_delay_ms(payload, poll_index)
    return max(0, min(UNICA_WAIT_MAX_WAIT_MS, delay))


# ---- W10: control search, пагинация unica.check, metadata readiness ----
# Политические решения этого блока сверены с реальными ответами Unica
# (2026-12-06, workspace uninitialized): unica.check возвращает
#   {ok, summary, data: {status, ready, discoveredReady, repositoryReady,
#                        readinessState, checks[], diagnosticCount,
#                        diagnostics[{code,message}]}, next[...],
#    page: {stoppedBy: "complete"}}
# page.stoppedBy === "complete" — маркер завершения пагинации; ready/
# repositoryReady — отдельные логические поля. Свежий не-ready evidence
# содержит status failed + diagnostic source_roots_missing: Stage 11 не
# допускается. Несверенная форма — INCOMPLETE, не PASS.

def _unica_check_page_evidence(page):
    """Извлекает сверенные и защищающие формы evidence страницы check.
    Возвращает dict с ключами status/ready/repositoryReady/readinessState/
    stoppedBy/diagnosticCodes/checksCount; нет признаков — {}."""
    if not isinstance(page, dict):
        return {}
    data = page.get("data") if isinstance(page.get("data"), dict) else None
    if data is not None:
        page_obj = page.get("page") if isinstance(page.get("page"), dict) else {}
        return {
            "status": data.get("status"),
            "ready": data.get("ready") is True,
            "repositoryReady": data.get("repositoryReady") is True,
            "readinessState": data.get("readinessState"),
            "stoppedBy": page_obj.get("stoppedBy") or page.get("stoppedBy"),
            "diagnostics": data.get("diagnostics") if isinstance(data.get("diagnostics"), list) else None,
            "diagnosticCount": data.get("diagnosticCount"),
            "diagnosticCodes": [
                d.get("code") for d in (data.get("diagnostics") or [])
                if isinstance(d, dict) and d.get("code")
            ],
            "checks": data.get("checks") if isinstance(data.get("checks"), list) else None,
            "checksCount": len(data.get("checks") or []) if isinstance(data.get("checks"), list) else -1,
        }
    # fallback (не сверенная форма): защищающий обход
    return {}


_UNICA_SUCCESS_STATES = frozenset((
    "ok", "ready", "success", "succeeded", "passed", "pass",
    "complete", "completed",
))
_UNICA_FAILURE_STATES = frozenset((
    "failed", "not_run", "notrun", "error", "errored", "not_ready",
    "working", "pending", "indexing", "incomplete", "partial", "cancelled", "canceled",
))


def _unica_check_page_verdict_ok(page):
    """Страница валидна только при явном ok:true и успешном data.status."""
    if not isinstance(page, dict) or page.get("ok") is not True:
        return False
    ev = _unica_check_page_evidence(page)
    status = ev.get("status")
    if not isinstance(status, str) or status.strip().lower() not in _UNICA_SUCCESS_STATES:
        return False
    readiness_state = ev.get("readinessState")
    if not isinstance(readiness_state, str) or readiness_state.strip().lower() not in _UNICA_SUCCESS_STATES:
        return False
    for key, value in _unica_payload_walk(page):
        if isinstance(key, str) and key.lower() in ("status", "state") and isinstance(value, str):
            if value.strip().lower() in _UNICA_FAILURE_STATES:
                return False
    return True


def _unica_check_page_has_ready_flags(page):
    """Возвращает только явно присутствующие ready/repositoryReady flags."""
    if not isinstance(page, dict):
        return False, False
    ev = _unica_check_page_evidence(page)
    return ev.get("ready") is True, ev.get("repositoryReady") is True


def _unica_check_page_diagnostics(page):
    """Возвращает исходный diagnostics[]; None означает отсутствие evidence."""
    ev = _unica_check_page_evidence(page)
    return ev.get("diagnostics")


def _unica_check_page_complete(page):
    """Только явный page.stoppedBy=complete подтверждает конец пагинации."""
    if not isinstance(page, dict):
        return False
    ev = _unica_check_page_evidence(page)
    return ev.get("stoppedBy") == "complete"


def _unica_check_item_ok(item):
    """Каждая непустая checks[] запись должна иметь явный положительный verdict."""
    if not isinstance(item, dict) or item.get("ok") is False:
        return False
    states = []
    for key, value in _unica_payload_walk(item):
        if isinstance(key, str) and key.lower() in ("status", "verdict", "outcome", "result") and isinstance(value, str):
            states.append(value.strip().lower())
    if any(state in _UNICA_FAILURE_STATES for state in states):
        return False
    if states:
        return all(state in _UNICA_SUCCESS_STATES for state in states)
    return item.get("ok") is True


def _unica_check_pages_complete(pages):
    """Проверяет полную последовательность страниц без пропусков и циклов.

    Поддерживаются два фактически используемых представления:
    1) каждая page-запись уже имеет stoppedBy=complete и не несёт cursor;
    2) промежуточные записи имеют nextCursor/next, последняя — stoppedBy=complete.
    Неизвестные/не-словарные записи всегда означают INCOMPLETE.
    """
    if not isinstance(pages, list) or not pages:
        return False
    if any(not isinstance(page, dict) for page in pages):
        return False

    def has_continuation(page):
        cursor = page.get("nextCursor") or page.get("next")
        return bool(cursor or page.get("hasMore") or page.get("has_more"))

    # Некоторые Unica responses return each collected page as independently
    # complete. Accept this only when no page advertises further pagination.
    if all(_unica_check_page_complete(page) and not has_continuation(page)
           for page in pages):
        return not _unica_check_page_has_cursor_loop(pages)

    # Cursor-chain representation: every non-terminal page must expose its
    # outgoing cursor; the terminal page must be explicitly complete.
    for page in pages[:-1]:
        if _unica_check_page_complete(page) or not has_continuation(page):
            return False
    last = pages[-1]
    if has_continuation(last):
        return False
    return (_unica_check_page_complete(last)
            and not _unica_check_page_has_cursor_loop(pages))


def _unica_control_symbol_from_text(text):
    """Извлекает имя существующей BSL-процедуры/функции из реально прочитанного модуля."""
    if not isinstance(text, str):
        return None
    m = re.search(
        r"(?:Процедура|Функция|Метод|Procedure|Function|Method)\s+"
        r"([A-Za-z_А-Яа-яЁё][A-Za-z0-9_А-Яа-яЁё]*)\s*\(",
        text, re.IGNORECASE)
    return m.group(1) if m else None


def _unica_control_search_params(symbol):
    """Точный control search: corpus text + role symbol."""
    if not isinstance(symbol, str) or not symbol.strip():
        return None
    return {"query": symbol.strip(), "corpus": "text", "role": "symbol"}


def _unica_control_search_valid(results):
    """Search валиден только при явном непустом hit/result payload, не content-text."""
    if not isinstance(results, dict):
        return False
    hit_fields = ("hits", "matches", "results", "items")
    for key, value in _unica_payload_walk(results):
        if not isinstance(key, str):
            continue
        low_key = key.lower()
        if low_key == "error" and value:
            return False
        if low_key == "iserror" and value is True:
            return False
        if low_key == "ok" and value is False:
            return False
        if low_key in ("status", "state") and isinstance(value, str):
            if value.strip().lower() in _UNICA_FAILURE_STATES | {"empty"}:
                return False
    for key, value in _unica_payload_walk(results):
        if not isinstance(key, str):
            continue
        low_key = key.lower()
        if low_key in hit_fields and isinstance(value, (list, tuple)) and any(bool(item) for item in value):
            return True
        if low_key in ("count", "total", "totalhits") and isinstance(value, int) and not isinstance(value, bool):
            if value > 0:
                return True
    return False


def _unica_readiness_stage11_ok(control_search_results, check_pages, metadata_read_ok):
    """Stage 11 gate: control search, все страницы/checks, diagnostics и metadata."""
    if not _unica_control_search_valid(control_search_results):
        return False
    if not _unica_check_pages_complete(check_pages):
        return False
    for page in check_pages:
        ev = _unica_check_page_evidence(page)
        if not ev or not _unica_check_page_verdict_ok(page):
            return False
        if ev.get("ready") is not True or ev.get("repositoryReady") is not True:
            return False
        diagnostics = ev.get("diagnostics")
        if not isinstance(diagnostics, list) or diagnostics:
            return False
        diagnostic_count = ev.get("diagnosticCount")
        if diagnostic_count is not None:
            if isinstance(diagnostic_count, bool) or diagnostic_count != len(diagnostics):
                return False
        checks = ev.get("checks")
        if not isinstance(checks, list) or not all(_unica_check_item_ok(item) for item in checks):
            return False
    return metadata_read_ok is True


def _unica_check_page_has_cursor_loop(pages, seen_cursors=None):
    """Обнаружение повторного nextCursor/next; current cursor не считается next."""
    if not isinstance(pages, list):
        return False
    if seen_cursors is None:
        seen_cursors = set()
    for page in pages:
        if not isinstance(page, dict):
            continue
        cursor = page.get("nextCursor") or page.get("next")
        if cursor is not None:
            key = json.dumps(cursor, sort_keys=True, ensure_ascii=False, default=str)
            if key in seen_cursors:
                return True
            seen_cursors.add(key)
    return False



def _wait_for_response(resp, want_id, timeout, progress_every=30):
    """Ожидает ответ id=want_id. Печатает лог-прогресс каждые
    progress_every секунд. Возвращает (True) при ответе."""
    waited = 0
    while want_id not in resp and waited < timeout:
        time.sleep(1)
        waited += 1
        if waited % progress_every == 0:
            print("[индекс] формируется… (уже %d с)" % waited)

    return want_id in resp


def _check_unica_index(plugin_root, target, work, timeout=900, progress_every=30):
    """В1: прогрев индекса Юники с гейтом готовности. initialize + первый
    unica_search (индекс строится минуты — ждём циклём с прогресс-строкой;
    префлайт НЕ проходит, пока индекс не готов). Готово → [OK]; иначе
    [FAIL] с путём исправления."""
    exe = os.path.join(plugin_root, "bootstrap", "bin", target,
                       "unica-bootstrap.exe"
                       if target == "win-x64" else "unica-bootstrap")
    init_req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                           "params": {"protocolVersion": "2024-11-05",
                                      "capabilities": {},
                                      "clientInfo": {"name": "preflight",
                                                     "version": "1.0"}}})
    search_req = json.dumps({
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "unica.search",  # канонический профиль bootstrap (v0.13)
                   "arguments": {"query": "Конфигурация", "limit": 1}}})
    try:
        import threading
        resp = {}

        with _run_bootstrap_proc([exe, "run", "--plugin-root", plugin_root],
                                 cwd=work) as proc:
            def _read(want_id):
                for line in proc.stdout:
                    try:
                        msg = json.loads(line.decode("utf-8"))
                    except Exception:
                        continue
                    if msg.get("id") == want_id:
                        resp[want_id] = msg
                        return

            if not _proc_write(proc, init_req):
                return [_line(_FAIL, "Unica index",
                              "initialize не ответил — сервер Unica не вышел; проверь кэш плагина/рантайм, сеть и v8project.yaml")]
            t1 = threading.Thread(target=_read, args=(1,), daemon=True)
            t1.start()
            if not _wait_for_response(resp, 1, min(60, timeout), progress_every):
                return [_line(_FAIL, "Unica index",
                              "initialize не ответил — сервер Unica не вышел; проверь кэш плагина/рантайм, сеть и v8project.yaml")]
            if not _proc_write(proc, search_req):
                return [_line(_FAIL, "Unica index",
                              "индекс не сформировался за %d с — проверь v8project.yaml, cf/cfe, кэш Unica, сеть; починить нельзя — ждать индекса больше нет; агент СТОП" % timeout)]
            t2 = threading.Thread(target=_read, args=(2,), daemon=True)
            t2.start()
            got = _wait_for_response(resp, 2, timeout, progress_every)
        if not got:
            return [_line(_FAIL, "Unica index",
                          "индекс не сформировался за %d с — проверь v8project.yaml, cf/cfe, кэш Unica, сеть; починить нельзя — ждать индекса больше нет; агент СТОП" % timeout)]
        status, why = _unica_index_verdict(resp[2])
        if status == "OK":
            return [_line(_OK, "Unica index",
                          "индекс готов — первый unica_search отвечает")]
        if status == "WARN":
            return [_line(_INCOMPLETE, "Unica index",
                          why + " — проверь v8project.yaml, cf/cfe, кэш Unica, сеть",
                          required=False)]
        return [_line(_FAIL, "Unica index",
                      why + " — проверь v8project.yaml, cf/cfe, кэш Unica, сеть")]
    except Exception as e:
        return [_line(_FAIL, "Unica index",
                      "прогрев не удался: %s — проверь кэш плагина, сеть и v8project.yaml" % str(e)[:80])]


def _work_folder_resolved(work):
    try:
        return os.path.realpath(work)
    except Exception:
        return os.path.abspath(work)


def _check_unica_v8project(work):
    """v8project.yaml в рабочей папке: наличие + схема + границы work-folder.

    Схема: dict с обязательным source-set (непустой список записей);
    каждая запись — dict с name (строка) и path (строка). Относительные
    пути — от каталога v8project.yaml. PF-06: пустые source-set/список/
    записи → FAIL; пути вне work-folder (`..` за пределы) → FAIL; ссылки
    (symlink/junction) разрешаются через realpath — дыра наружу не проходит.
    Абсолютные пути ВНЕ work-folder — допустимы (образцы 1С могут жить
    вне рабочей папки), докладываются отдельно, но не блокируют.
    """
    path = os.path.join(work, "v8project.yaml")
    if not os.path.isfile(path):
        return [_line(_WARN, "Unica v8project", "нет v8project.yaml — создаётся агентом в стадии 2 по фактическим данным unica.view {} (Шаг 1 п.4)")]
    try:
        from yaml import safe_load
        with open(path, encoding="utf-8") as f:
            data = safe_load(f)
    except Exception as e:
        return [_line(_FAIL, "Unica v8project", "не читается: %s" % str(e)[:120])]
    if data is None:
        return [_line(_FAIL, "Unica v8project", "пустой файл — нужен source-set")]
    if not isinstance(data, dict):
        return [_line(_FAIL, "Unica v8project", "не является словарём схемы (ожидается mapping)")]
    ss = data.get("source-set")
    if ss is None:
        return [_line(_FAIL, "Unica v8project", "нет обязательного ключа source-set")]
    if not isinstance(ss, list):
        return [_line(_FAIL, "Unica v8project", "source-set должен быть списком записей")]
    if not ss:
        return [_line(_FAIL, "Unica v8project",
                      "source-set пуст — cf/cfe обязательны для Unica")]
    work_real = _work_folder_resolved(work)
    out = []
    abs_paths = {}
    for i, entry in enumerate(ss):
        if not isinstance(entry, dict):
            out.append(_line(_FAIL, "Unica v8project",
                             "source-set[%d]: не словарь" % i))
            continue
        name = entry.get("name")
        if not name or not isinstance(name, str):
            out.append(_line(_FAIL, "Unica v8project",
                             "source-set[%d]: нет имени (name: str)" % i))
            continue
        p = entry.get("path")
        if not p or not isinstance(p, str):
            out.append(_line(_FAIL, "Unica v8project",
                             "%s: нет path (строка)" % name))
            continue
        full = p if os.path.isabs(p) else os.path.join(work, p)
        # границы work-folder: path не должен уходить за него через `..`
        rel_normalized = os.path.normpath(full)
        real = os.path.realpath(rel_normalized)
        try:
            inside = os.path.commonpath([work_real, real]) == work_real
        except ValueError:
            inside = False
        if not inside and not os.path.isabs(p):
            out.append(_line(_FAIL, "Unica v8project",
                             "%s: путь %s выходит за пределы рабочей папки" % (name, p)))
            continue
        if not os.path.exists(rel_normalized):
            out.append(_line(_FAIL, "Unica v8project",
                             "%s: путь не существует: %s" % (name, p)))
            continue
        if not os.path.isdir(rel_normalized):
            out.append(_line(_FAIL, "Unica v8project",
                             "%s: путь не является каталогом: %s" % (name, p)))
            continue
        abs_paths[name] = real
        try:
            os.listdir(real)
        except OSError as e:
            out.append(_line(_FAIL, "Unica v8project",
                             "%s: каталог недоступен для чтения: %s" % (name, str(e)[:100])))
            continue
        if not os.path.isabs(p) and not inside:
            out.append(_line(_WARN, "Unica v8project",
                             "%s: относительный путь разрешается вне рабочей папки (symlink): %s" % (name, p)))
    if not out:
        # run-59 (Часть E): готовая строка копипаста для find_config
        out.append(_line(_OK, "Unica v8project",
                         "пути cf/cfe валидны; копипаст: "
                         "--config ext=%s --config main=%s"
                         % (abs_paths.get("cfe", ""), abs_paths.get("main", ""))))
    return out


def _check_unica_plugin_link(plugin_base=None, config_path=None):
    """preflight-restart-check (2026-11-22): связка плагин unica ↔ клиент
    ZCode — скриптовый вердикт о перезапуске. Единственная легитимная
    причина рестарта — FAIL связки (не подключён / версия кэша ≠
    заявленной). Возвращает (lines, ok)."""
    import json as _json
    lines = []
    if plugin_base and not config_path:
        # инъекция (тесты/подмена кэша без своего config.json) — связка
        # с реальным config.json не проверяется: сравнение было бы
        # ложным FAIL. Полная проверка — plugin_base=None (прод) или
        # config_path задан явно (тест связки).
        return [], True
    cfg_path = config_path or os.path.join(
        "~", ".zcode", "cli", "config.json")
    cfg_path = os.path.expanduser(cfg_path)
    base = os.path.expanduser(plugin_base or _UNICA_PLUGIN_BASE)
    declared_version = None
    enabled = False
    try:
        with open(cfg_path, encoding="utf-8") as f:
            cfg = _json.load(f)
    except Exception as e:
        lines.append(_line(_FAIL, "Unica link",
                           "config.json клиента не читается: %s" % str(e)[:100]))
        lines.append(_line("ДЕЙСТВИЕ", "", "перезапусти ZCode после установки плагина"))
        return lines, False
    blob = _json.dumps(cfg, ensure_ascii=False)

    bs = chr(92)
    ver_re = re.compile("unica[" + bs + bs + "/](" + bs + "d+" + bs + "."
                        + bs + "d+" + bs + "." + bs + "d+)")
    # PF-05-1: фактическое включение плагина — plugins.enabledPlugins["unica@unica"]
    # должно быть истинным. Наличие ключа при False — НЕ включено (и
    # обратно: отсутствие ключа — тоже не включено). Дополнительно — версия
    # из command (mcp.servers.unica.command) как запасной источник.
    plugins = cfg.get("plugins") if isinstance(cfg, dict) else None
    enabled_plugins = (plugins.get("enabledPlugins") if isinstance(plugins, dict) else None)
    if isinstance(enabled_plugins, dict):
        enabled = bool(enabled_plugins.get("unica@unica"))
        ent = enabled_plugins.get("unica@unica")
        if isinstance(ent, dict):
            declared_version = ent.get("version") or declared_version
    else:
        enabled = False

    def _walk(o):
        nonlocal declared_version
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "command" and isinstance(v, str):
                    m = ver_re.search(v)
                    if m:
                        declared_version = m.group(1)
                _walk(v)
        elif isinstance(o, list):
            for v in o:
                _walk(v)
    _walk(cfg)
    if not enabled:
        lines.append(_line(_FAIL, "Unica link",
                           "плагин unica не подключён в config.json клиента"))
        lines.append(_line("ДЕЙСТВИЕ", "", "перезапусти ZCode после установки"))
        return lines, False

    # unica-live-session-warmup §1: регистрация MCP-сервера в config.json
    # клиента. Отсутствие mcp.servers.unica → сервер не запущен в сессии →
    # FAIL (не WARN, не зелёный статус): плагин включён, но живой сессии нет.
    mcp = cfg.get("mcp") if isinstance(cfg, dict) else None
    mcp_servers = mcp.get("servers") if isinstance(mcp, dict) else None
    unica_srv = mcp_servers.get("unica") if isinstance(mcp_servers, dict) else None
    if not isinstance(unica_srv, dict) or not unica_srv.get("command"):
        lines.append(_line(_FAIL, "Unica link",
                           "mcp.servers.unica отсутствует в config.json — сервер не зарегистрирован"))
        lines.append(_line("ДЕЙСТВИЕ", "", "зарегистрируй mcp.servers.unica (плагин Unica) и перезапусти сессию"))
        return lines, False
    command = os.path.expanduser(unica_srv.get("command"))
    if not os.path.isfile(command):
        lines.append(_line(_FAIL, "Unica link",
                           "mcp.servers.unica.command указывает на несуществующий файл: %s" % command))
        lines.append(_line("ДЕЙСТВИЕ", "", "переустанови плагин Unica (кэш рантайма) и перезапусти ZCode"))
        return lines, False
    # версия — из mcp.servers.unica.command конкретно (не из произвольного
    # command-поля): источник для сравнения с кэшем плагина.
    m = ver_re.search(command)
    if m:
        declared_version = m.group(1)

    versions = [d for d in (os.listdir(base) if os.path.isdir(base) else [])
                if os.path.isdir(os.path.join(base, d))]
    if declared_version:
        # заявленная версия — единственный источник выбора кэша плагина;
        # отсутствие точного каталога = обновление не применено
        if declared_version not in versions:
            lines.append(_line(_FAIL, "Unica link",
                               "обновление не применено: кэш не содержит заявленной "
                               "версии v%s" % declared_version))
            lines.append(_line("ДЕЙСТВИЕ", "", "перезапусти ZCode"))
            return lines, False
        cache_version = declared_version
    else:
        cache_version = max(versions, key=lambda v: [int(x) for x in v.split(".") if x.isdigit()]) if versions else None
    if cache_version and declared_version and cache_version != declared_version:
        lines.append(_line(_FAIL, "Unica link",
                           "обновление не применено: кэш v%s, заявлено v%s"
                           % (cache_version, declared_version)))
        lines.append(_line("ДЕЙСТВИЕ", "", "перезапусти ZCode"))
        return lines, False
    lines.append(_line(_OK, "Unica link",
                       "плагин подключён (v%s) — перезапуск не требуется — работать"
                       % (cache_version or "?")))
    return lines, True


def _check_unica_session(work, log_path=None, session_id=None):
    """unica-live-session-warmup §2: живая MCP-сессия Unica в АКТИВНОЙ
    сессии клиента. Читает лог `~/.zcode/cli/log/zcode-<дата>.jsonl` и
    сверяет события unica: последнее `mcp.server.connected` с
    sessionId == активной сессии (env ZCODE_SESSION_ID) и workspaceKey
    рабочей папки, без `failed`/`closed` после → [OK]; иначе [FAIL]
    (перезапуск сессии); нет evidence активной сессии ZCode →
    [INCOMPLETE] и блокер (поддерживаемый host — только ZCode). Возвращает [строки]."""
    session_id = session_id or os.environ.get("ZCODE_SESSION_ID")
    if not session_id:
        return [_line(_INCOMPLETE, "Unica session",
                      "нет evidence активной сессии ZCode (ZCODE_SESSION_ID) — "
                      "поддерживается только ZCode; проверка не пройдена, "
                      "не принимайте за PASS",
                      required=True)]
    if log_path is None:
        import datetime
        log_dir = os.path.join("~", ".zcode", "cli", "log")
        log_path = os.path.expanduser(os.path.join(
            log_dir, "zcode-%s.jsonl" % datetime.date.today().isoformat()))
    work_key = os.path.normcase(os.path.normpath(_work_folder_resolved(work)))
    try:
        with open(log_path, encoding="utf-8") as f:
            events = [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return [_line(_FAIL, "Unica session",
                      "сервер unica не подключён к активной сессии (лог пуст/нет событий)")]
    except Exception as e:
        return [_line(_FAIL, "Unica session",
                      "лог клиента не читается: %s" % str(e)[:80])]
    last_connected_idx = None
    failed_after = False
    for idx, o in enumerate(events):
        if o.get("event") not in ("mcp.server.connected", "mcp.server.failed",
                                  "mcp.server.closed"):
            continue
        ctx = o.get("context") or {}
        if ctx.get("mcpServerName") != "unica":
            continue
        sid = o.get("sessionId")
        if o["event"] == "mcp.server.connected":
            wkey = os.path.normcase(os.path.normpath(ctx.get("workspaceKey") or ""))
            if sid == session_id and wkey == work_key:
                last_connected_idx = idx
                failed_after = False
        elif sid == session_id and last_connected_idx is not None \
                and idx > last_connected_idx:
            failed_after = True
    if last_connected_idx is None:
        return [_line(_FAIL, "Unica session",
                      "сервер unica не подключён к активной сессии (нет connected "
                      "для sessionId/рабочей папки) — перезапусти сессию")]
    if failed_after:
        return [_line(_FAIL, "Unica session",
                      "соединение unica закрыто/сбилось после connected "
                      "(failed/closed) — перезапусти сессию")]
    return [_line(_OK, "Unica session",
                  "живая сессия MCP подключена (sessionId + рабочая папка)")]


def _unica_plugin_block(work, plugin_base=None, do_handshake=True):
    """Фрагмент «unica MCP plugin»: связка с клиентом (mcp.servers.unica) →
    живая MCP-сессия (лог клиента) → кэш плагина → компоненты/bootstrap →
    handshake → информационная строка о прогреве в сессии (агент). Preflight
    НЕ прогревает индекс и НЕ заявляет его готовность (unica-live-session-warmup)."""
    lines = []
    link_lines, _link_ok = _check_unica_plugin_link(plugin_base)
    lines.extend(link_lines)
    plugin_root, manifest = _unica_plugin_root(plugin_base)
    if plugin_root is None:
        lines.append(_line(_FAIL, "Unica", "кэш плагина не найден: %s" % os.path.expanduser(_UNICA_PLUGIN_BASE)))
        lines.append(_line("ДЕЙСТВИЕ", "", "агент: установить плагин Unica (marketplace) и перезапустить сессию"))
        return lines
    target = _unica_target()
    version = (manifest or {}).get("pluginVersion", "?")
    lines.append(_line(_OK, "Unica", "кэш плагина: %s (v%s, target %s)" % (plugin_root, version, target)))
    if manifest is None:
        lines.append(_line(_FAIL, "Unica", "runtime-manifest.json не читается"))
        lines.append(_line("ДЕЙСТВИЕ", "", "агент: переустановить плагин Unica"))
        return lines
    for comp, desc in ((".mcp.json", "MCP-конфиг"), ("bootstrap", "bootstrap"),
                       ("runtime-manifest.json", "манифест")):
        p = os.path.join(plugin_root, comp)
        if os.path.exists(p):
            lines.append(_line(_OK, "Unica plugin", "%s: %s" % (desc, p)))
        else:
            lines.append(_line(_FAIL, "Unica plugin", "%s отсутствует: %s" % (desc, p)))
    boot = _unica_bootstrap(plugin_root, target)
    if os.path.isfile(boot):
        lines.append(_line(_OK, "Unica bootstrap", boot))
    else:
        lines.append(_line(_FAIL, "Unica bootstrap", "бинарник для %s отсутствует: %s" % (target, boot)))
        lines.append(_line("ДЕЙСТВИЕ", "", "агент: переустановить плагин Unica"))
        return lines
    if do_handshake:
        # handshake доказывает работоспособность бинарника кэша — НЕ сессию
        # и НЕ индекс (unica-live-session-warmup §3).
        lines.extend(_check_unica_handshake(plugin_root, target))
    # unica-live-session-warmup §2: живая MCP-сессия Unica в АКТИВНОЙ сессии
    # клиента — проверяется скриптом по логу событий; FAIL = блокер (перезапуск).
    lines.extend(_check_unica_session(work))
    # unica-live-session-warmup §3: preflight НЕ прогревает индекс и НЕ
    # заявляет его готовность. Прогрев — первым живым вызовом unica.search в
    # активной сессии (оркестрация скилла); индекс живёт в RAM процесса живой
    # сессии, а не во временном процессе preflight.
    lines.append(_line(_OK, "Unica warmup",
                       "прогрев — первым живым вызовом unica.search в активной "
                       "сессии (агент); preflight индекс не прогревает и "
                       "готовность не заявляет", required=False))
    return lines


def _runtime_cache_slice(plugin_root, manifest, runtime_base=None,
                         network=None, extra_lines=None):
    """Проверяет runtime по runtime-manifest; prefetch считается успешным
    только после повторной проверки наличия и SHA-256 каждого файла."""
    lines = []
    target = _unica_target()
    rbase = os.path.expanduser(
        runtime_base or _unica_runtime_base())

    def emit(status, name, detail="", **kwargs):
        line = _line(status, name, detail, **kwargs)
        lines.append(line)
        return line

    if runtime_base is None:
        # Продовый путь: доказывать согласованность MCP command и эффективного
        # runtime root (один cache root для Preflight / bootstrap / MCP).
        evidence = _unica_runtime_root_evidence(rbase)
        if evidence:
            emit(evidence[0], "Unica runtime", evidence[1], required=False,
                 user_message=False)

    def inspect_artifacts(mset):
        inspected = []
        for artifact, art in (mset.get("artifacts") or {}).items():
            t = (art.get("targets") or {}).get(target)
            if not t:
                continue
            ver = art.get("version")
            sha = (t.get("asset") or {}).get("sha256")
            art_dir = os.path.join(rbase, artifact, "%s--%s" % (ver, sha), target)
            ready = os.path.join(art_dir, ".ready.json")
            issue = None
            for entry in (t.get("files") or []):
                rel = entry.get("path")
                if not isinstance(rel, str) or not rel:
                    issue = "manifest содержит некорректный путь файла"
                    break
                fp = os.path.join(art_dir, rel)
                if not os.path.isfile(fp):
                    issue = ("рассинхрон: .ready.json заявляет готовность, но %s нет" % rel
                             if os.path.exists(ready) else "%s отсутствует" % rel)
                    break
                try:
                    actual = _sha256(fp)
                except OSError as e:
                    issue = "%s: файл недоступен для проверки: %s" % (rel, str(e)[:120])
                    break
                if actual != entry.get("sha256"):
                    issue = "%s: хеш не совпадает (SHA-256)" % rel
                    break
            inspected.append({
                "artifact": artifact,
                "version": ver,
                "file_count": len(t.get("files") or []),
                "issue": issue,
            })
        return inspected

    def emit_inspection(inspected):
        for row in inspected:
            if row["issue"]:
                emit(_FAIL, "Unica runtime",
                      "%s: %s" % (row["artifact"], row["issue"]))
            else:
                emit(_OK, "Unica runtime",
                      "%s v%s: %d файл(ов) проверено" %
                      (row["artifact"], row["version"], row["file_count"]))

    initial = inspect_artifacts(manifest)
    missing = [row for row in initial if row["issue"]]
    if extra_lines:
        lines.extend(extra_lines)
    partial = os.path.join(rbase, ".partial")

    def report_partial():
        if os.path.isdir(partial):
            for sub in sorted(os.listdir(partial)):
                sp = os.path.join(partial, sub)
                if os.path.isdir(sp) and os.listdir(sp):
                    emit(_WARN, "Unica runtime",
                          "незавершённая докачка: .partial/%s" % sub)

    if not missing:
        emit_inspection(initial)
        report_partial()
        return lines

    if network is not None:
        proxied, net_lines = network
    else:
        proxied, net_lines = _check_unica_network()
    lines.extend(net_lines)

    if not proxied:
        emit_inspection(initial)
        emit("ДЕЙСТВИЕ", "",
              "агент: отсутствует доступный прокси; проверьте сеть и runtime cache")
        report_partial()
        return lines

    emit("ДЕЙСТВИЕ", "",
          "докачиваю runtime через bootstrap prefetch (target=%s)" % target)
    if not _unica_prefetch(plugin_root, target, proxied):
        emit_inspection(initial)
        emit(_FAIL, "Unica runtime", "bootstrap prefetch завершился ошибкой")
        emit("ДЕЙСТВИЕ", "",
              "агент: изучите диагностику bootstrap; не запускайте workspace-вызовы")
        diagnostic = globals().get("_UNICA_PREFETCH_DIAGNOSTIC", "")
        if diagnostic:
            emit("ДИАГНОСТИКА", "Unica prefetch", diagnostic, required=False,
                  user_message=False)
        report_partial()
        return lines

    # Bootstrap exit code 0 is not sufficient: freshly re-read
    # runtime-manifest.json from the selected plugin root and verify every
    # declared file digest before clearing the blocker. Reusing the stale
    # in-memory manifest would accept files that were declared after it was
    # read.
    fresh_manifest = None
    try:
        with open(os.path.join(plugin_root, "runtime-manifest.json"),
                  encoding="utf-8") as f:
            fresh_manifest = json.load(f)
    except Exception:
        fresh_manifest = None
    if not isinstance(fresh_manifest, dict):
        emit(_FAIL, "Unica runtime",
              "после prefetch runtime-manifest.json не читается снова")
        emit("ДЕЙСТВИЕ", "",
              "агент: проверьте runtime-manifest.json и runtime cache; "
              "код 0 bootstrap не подтверждает установку")
        report_partial()
        return lines
    refreshed = inspect_artifacts(fresh_manifest)
    remaining = [row for row in refreshed if row["issue"]]
    emit_inspection(refreshed)
    if remaining:
        names = ", ".join(row["artifact"] for row in remaining)
        emit(_FAIL, "Unica runtime",
              "bootstrap завершился с кодом 0, но артефакты не прошли повторную проверку: %s" %
              names)
        emit("ДЕЙСТВИЕ", "",
              "агент: проверьте runtime-manifest.json, runtime cache path, распаковку и .partial; "
              "код 0 bootstrap не подтверждает установку")
        diagnostic = globals().get("_UNICA_PREFETCH_DIAGNOSTIC", "")
        if diagnostic:
            emit("ДИАГНОСТИКА", "Unica prefetch", diagnostic, required=False,
                  user_message=False)
        report_partial()
        return lines

    emit(_FIXED, "Unica runtime",
          "bootstrap prefetch завершён; все объявленные файлы и SHA-256 повторно проверены")
    report_partial()
    return lines

def _unica_runtime_cache_slice(plugin_root, manifest, runtime_base=None,
                               network=None):
    return _runtime_cache_slice(plugin_root, manifest, runtime_base, network)


def _check_unica_runtime_row(work, plugin_base=None, runtime_base=None, network=None):
    """Фрагмент строки «unica runtime (unica.exe)»."""
    plugin_root, manifest = _unica_plugin_root(plugin_base)
    if plugin_root is None:
        return [_line(_FAIL, "Unica", "кэш плагина не найден: %s" % os.path.expanduser(_UNICA_PLUGIN_BASE)),
                _line("ДЕЙСТВИЕ", "", "агент: установить плагин Unica (marketplace) и перезапустить сессию")]
    if manifest is None:
        return [_line(_FAIL, "Unica runtime", "runtime-manifest.json не читается"),
                _line("ДЕЙСТВИЕ", "", "агент: переустановить плагин Unica")]
    return _unica_runtime_cache_slice(plugin_root, manifest, runtime_base, network)


def _check_unica_plugin_row(work, plugin_base=None, do_handshake=True):
    """Фрагмент строки «unica MCP plugin»."""
    return _unica_plugin_block(work, plugin_base, do_handshake=do_handshake)


def _check_unica_v8project_row(work):
    return _check_unica_v8project(work)


def check_unica(work, plugin_base=None, runtime_base=None,
                do_handshake=True, network=None):
    """Host/runtime диагностика Unica: плагин, runtime, сеть/прокси,
    handshake и активная сессия. Workspace v8project проверяется отдельно
    по Phase B dependency row; этот helper не должен запускать её."""
    lines = []
    link_lines, _link_ok = _check_unica_plugin_link(plugin_base)
    lines.extend(link_lines)
    plugin_root, manifest = _unica_plugin_root(plugin_base)
    if plugin_root is None:
        lines.append(_line(_FAIL, "Unica", "кэш плагина не найден: %s" % os.path.expanduser(_UNICA_PLUGIN_BASE)))
        lines.append(_line("ДЕЙСТВИЕ", "", "агент: установить плагин Unica (marketplace) и перезапустить сессию"))
        return lines
    target = _unica_target()
    version = (manifest or {}).get("pluginVersion", "?")
    lines.append(_line(_OK, "Unica", "кэш плагина: %s (v%s, target %s)"
                       % (plugin_root, version, target)))
    if manifest is None:
        lines.append(_line(_FAIL, "Unica", "runtime-manifest.json не читается"))
        lines.append(_line("ДЕЙСТВИЕ", "", "агент: переустановить плагин Unica"))
        return lines
    # компоненты кэша плагина
    for comp, desc in ((".mcp.json", "MCP-конфиг"), ("bootstrap", "bootstrap"),
                       ("runtime-manifest.json", "манифест")):
        p = os.path.join(plugin_root, comp)
        if os.path.exists(p):
            lines.append(_line(_OK, "Unica plugin", "%s: %s" % (desc, p)))
        else:
            lines.append(_line(_FAIL, "Unica plugin", "%s отсутствует: %s" % (desc, p)))
    boot = _unica_bootstrap(plugin_root, target)
    if os.path.isfile(boot):
        lines.append(_line(_OK, "Unica bootstrap", boot))
    else:
        lines.append(_line(_FAIL, "Unica bootstrap", "бинарник для %s отсутствует: %s" % (target, boot)))
        lines.append(_line("ДЕЙСТВИЕ", "", "агент: переустановить плагин Unica"))
        return lines
    # кэш рантайма: бинарники по манифесту + целостность + рассинхрон,
    # незавершённые докачки, сеть/прокси, авто-исправление — единым фрагментом
    lines.extend(_runtime_cache_slice(plugin_root, manifest, runtime_base,
                                      network))
    # живой handshake (финальная проверка «Unica работает») — доказывает
    # работоспособность бинарника кэша, не сессию и не индекс
    if do_handshake:
        lines.extend(_check_unica_handshake(plugin_root, target))
    # unica-live-session-warmup §2: живая MCP-сессия в активной сессии клиента
    lines.extend(_check_unica_session(work))
    # unica-live-session-warmup §3: preflight не прогревает индекс и не
    # заявляет его готовность — прогрев первым живым вызовом (агент)
    lines.append(_line(_OK, "Unica warmup",
                       "прогрев — первым живым вызовом unica.search в активной "
                       "сессии (агент); preflight индекс не прогревает и "
                       "готовность не заявляет", required=False))
    return lines


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="рабочая папка проекта пользователя")
    ap.add_argument("--harness", default="zcode", choices=["zcode", "claude-code", "codex", "other"])
    ap.add_argument("--phase", choices=["A", "B", "all"], default="all",
                    help="A — только Phase A (Phase B → DEFERRED, код 2); "
                         "B — только Phase B; all — обе фазы (дефолт)")
    ap.add_argument("--run-id", default=None, metavar="RUN_ID",
                    help="W06: token same-run handoff (--phase B only); "
                         "получен от Phase A ([PHASE_A_HANDOFF])")
    ap.add_argument("--prepare-format-agent", action="store_true",
                    help="явно скопировать проверенный runtime format-agent в <work>/format-agent-skill; отдельный шаг Phase B preparation")
    args = ap.parse_args()
    if args.prepare_format_agent:
        if args.phase != "all" or args.run_id:
            ap.error("--prepare-format-agent запускается отдельно, без --phase B и --run-id")
        print("== PREPARE FORMAT-AGENT ==")
        _reset_results()
        if check_write(args.work):
            check_format_agent(args.work, prepare=True)
        _print_final_report("all")
        sys.exit(_final_exit_code("all"))
    if args.run_id and args.phase != "B":
        print("[FAIL] --run-id допустим только с --phase B")
        sys.exit(1)
    if args.phase == "B" and not args.run_id:
        print("[FAIL] финальный --phase B требует --run-id из успешной Phase A")
        print("ДЕЙСТВИЕ: повторить Phase A и передать тот же run_id в Phase B")
        sys.exit(1)

    print("== PREFLIGHT tz-rezultat-hz ==")
    _reset_results()
    try:
        _main_body(args)
    except SystemExit:
        raise
    except Exception as e:
        _line(_FAIL, "preflight", "непредвиденная ошибка: %s" % str(e)[:200])
        _line("ДЕЙСТВИЕ", "", "агент: запустить preflight заново; ошибка не должна маскироваться")
    finally:
        _print_final_report(args.phase, getattr(args, "run_id", None))
        if getattr(args, "run_id", None) and args.phase == "B":
            _cleanup_handoff(args.run_id)
    exit_code = _final_exit_code(args.phase)
    if exit_code == 1 and not has_emitted_blocking_user_message():
        emit_user_message("preflight_unexpected")
    sys.exit(exit_code)


def _print_final_report(phase="all", run_id=None):
    print("== КОНЕЦ ОТЧЁТА ==")
    blocking = _blocking_results()
    warns = sum(1 for r in _RESULTS if r["status"] == _WARN)
    deferred = sum(1 for r in _RESULTS if r["status"] == _DEFERRED)
    print("проверок: %d; обязательных FAIL/INCOMPLETE/SKIP: %d; WARN: %d; DEFERRED: %d"
          % (len(_RESULTS), len(blocking), warns, deferred))
    if blocking:
        print("блокеры:")
        for b in blocking[:10]:
            print("  [%s] %s" % (b["status"], b["name"]))
        print("действий: выполнить ДЕЙСТВИЯ из отчёта; ничего не запускать поверх [FAIL]")
    elif phase == "A":
        if _HANDOFF_STATE == "ok":
            print("Phase A завершена; handoff записан — Phase B в отдельном процессе: --phase B --run-id <token>")
        elif _HANDOFF_STATE == "fail":
            print("Phase A НЕ завершилась безопасно — handoff не создан (%s); "
                  "Phase B запускать нельзя, повторите Phase A" % _HANDOFF_ERROR)
        else:
            print("Phase A завершена; проект ещё не готов (Phase B не выполнялась)")
    else:
        print("блокеров нет — запрошенный объём завершён; WARN — допустимы, см. отчёт")
    if phase == "B":
        if run_id:
            print("Примечание: Phase B с handoff (same-run) — стабильные Phase A строки перефиксированы, "
                  "session-bound перепроверены; финальный read-only Phase B — в W08.")
        else:
            print("Примечание: standalone --phase B — промежуточная проверка, а не подтверждение полной готовности Unica. "
                  "Same-run handoff — --phase B --run-id <token>; финальный read-only Phase B — в W08.")



# Same-run handoff (W06): Phase A -> Phase B, separate processes.
HANDOFF_SCHEMA = "tz-preflight-phase-a/v1"
HANDOFF_MAX_TTL_SECONDS = 4 * 3600
_HANDOFF_RUN_RE = re.compile(r"^[0-9a-f]{32}$")
_HANDOFF_STATE = "none"  # none | ok | fail
_HANDOFF_ERROR = ""


def _canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def _sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _sha256_text(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def _rfc3339(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S") + "Z"


def _work_root_sha256(work):
    return _sha256_text(os.path.realpath(os.path.normpath(work)))


def _host_fingerprint_sha256():
    import platform
    return _sha256_text(_canonical_json({
        "system": platform.system(),
        "machine": platform.machine(),
        "platform": sys.platform,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
    }))


def _deps_sha256():
    parts = []
    for rel in ("references/deps.yaml", "references/deps.template.ru.yaml"):
        p = os.path.join(_SKILL_DIR, rel)
        try:
            with open(p, "rb") as f:
                parts.append(f.read())
        except Exception:
            parts.append(None)
    payload = _canonical_json({
        "deps_hash": _sha256_bytes(parts[0] or b""),
        "template_hash": _sha256_bytes(parts[1] or b""),
        "deps_present": parts[0] is not None,
        "template_present": parts[1] is not None,
    })
    return _sha256_text(payload)


def _build_sha256():
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(here, "preflight.py"), "rb") as f:
            src_bytes = f.read()
    except Exception:
        src_bytes = b""
    return _sha256_text(_canonical_json({
        "schema": HANDOFF_SCHEMA,
        "source_sha256": _sha256_bytes(src_bytes),
    }))


# --- Same-run handoff: per-row input fingerprints (W06 corrective) ---
# Each fingerprint reflects the REAL inputs of the corresponding check.
# Fingerprints contain only hashes and safe version/size markers — no
# secrets, file contents, or absolute paths.


def _handoff_base_dir():
    return os.path.join(tempfile.gettempdir(), "tz-rezultat-hz", "preflight")


def _handoff_sidecar_path(run_id):
    return os.path.join(_handoff_base_dir(), run_id, "phase-a.json")


def _is_reparse_point(path):
    """Windows reparse point (junction/symlink). False outside Windows or on error."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        attrs = ctypes.windll.kernel32.GetFileAttributesW(path)
        if attrs == 0xFFFFFFFF:
            return False
        return bool(attrs & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
    except Exception:
        return False


def _cleanup_handoff(run_id):
    """Best-effort sidecar removal (terminal Phase B or expiry).

    Security: an invalid run_id (absolute path, `..`, extra symbols,
    newline) must NOT touch the filesystem at all. A valid run_id must
    stay inside the handoff base dir, and a run dir that is itself a
    symlink/reparse point (и поэтому может указывать на ДРУГУЮ рабочую
    папку внутри базовой директории) не трогаем никогда.
    """
    if not isinstance(run_id, str) or not _HANDOFF_RUN_RE.fullmatch(run_id):
        return
    try:
        base = _handoff_base_dir()
        p = os.path.join(base, run_id)
        if not os.path.lexists(p):
            return
        import stat
        try:
            st = os.lstat(p)
        except Exception:
            return
        if stat.S_ISLNK(st.st_mode):
            return
        if _is_reparse_point(p):
            return
        base_real = os.path.realpath(base)
        real = os.path.realpath(p)
        if os.path.dirname(real) != base_real or os.path.basename(real) != run_id:
            return
        f = os.path.join(real, "phase-a.json")
        if os.path.isfile(f) and not os.path.islink(f):
            try:
                os.remove(f)
            except Exception:
                pass
        try:
            os.rmdir(real)
        except Exception:
            pass
    except Exception:
        pass


def _active_python_path():
    try:
        _ensure_skill_path()
        import bootstrap
        root = bootstrap._resolve_root()
        m = bootstrap.read_manifest(root)
        return bootstrap.active_python(root, m)
    except Exception:
        return None


def _skill_dir_for(name, work):
    home = os.path.expanduser("~")
    for b in (os.path.join(work, ".zcode", "skills"),
              os.path.join(home, ".zcode", "skills"),
              os.path.join(home, ".agents", "skills")):
        d = os.path.join(b, name)
        if os.path.isfile(os.path.join(d, "SKILL.md")):
            return d
    return None


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _fingerprint_file_bytes(path):
    try:
        return "file:" + _sha256_file(path)
    except FileNotFoundError:
        return "file:missing"
    except Exception:
        return None

def _fingerprint_file_stat(path):
    try:
        st = os.stat(path)
        return "stat:%d:%d" % (st.st_size, int(st.st_mtime))
    except FileNotFoundError:
        return "stat:missing"
    except Exception:
        return None

def _tree_fingerprint(path):
    """Hash the complete tree; incomplete traversal or a link => unknown."""
    import stat
    original = os.path.abspath(path)
    try:
        root_stat = os.lstat(original)
        if (stat.S_ISLNK(root_stat.st_mode) or not stat.S_ISDIR(root_stat.st_mode)
                or _is_reparse_point(original)):
            return None
        abs_path = os.path.realpath(original)
    except Exception:
        return None
    entries = []

    def _walk_error(error):
        raise error

    try:
        for root_, dirs, files in os.walk(
                abs_path, topdown=True, followlinks=False, onerror=_walk_error):
            kept_dirs = []
            for dirname in sorted(dirs):
                if dirname == "__pycache__":
                    continue
                dp = os.path.join(root_, dirname)
                st = os.lstat(dp)
                if (stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode)
                        or _is_reparse_point(dp)):
                    return None
                rel = os.path.relpath(dp, abs_path).replace(os.sep, "/")
                entries.append(["D", rel])
                kept_dirs.append(dirname)
            dirs[:] = kept_dirs
            for fn in sorted(files):
                if fn.endswith((".pyc", ".pyo")):
                    continue
                fp = os.path.join(root_, fn)
                st = os.lstat(fp)
                if (stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode)
                        or _is_reparse_point(fp)):
                    return None
                rel = os.path.relpath(fp, abs_path).replace(os.sep, "/")
                entries.append(["F", rel, st.st_size, _sha256_file(fp)])
    except Exception:
        return None
    entries.sort(key=lambda e: (e[1], e[0]))
    return "tree:%d:%s" % (len(entries), _sha256_text(_canonical_json(entries)))

def _fingerprint_harness(harness):
    if not harness:
        return None
    return "harness:" + _sha256_text(str(harness))


_FP_RUNTIME_PROBE = (
    "import sys, platform, json\n"
    "print(json.dumps({"
    "'v': platform.python_version(), "
    "'i': platform.python_implementation(), "
    "'s': platform.system(), "
    "'m': platform.machine(), "
    "'vi': list(sys.version_info[:3]), "
    "'ver': sys.version}))"
)


def _fingerprint_runtime_row():
    """Hash the active interpreter binary and isolated runtime probe."""
    py = _active_python_path()
    if not py:
        return None
    try:
        st = os.stat(py)
        binary_sha = _sha256_file(py)
        r = subprocess.run([py, "-I", "-c", _FP_RUNTIME_PROBE],
                           capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        if getattr(r, "returncode", 0) != 0:
            return None
        info = None
        for ln in (r.stdout or "").splitlines():
            ln = ln.strip()
            if ln.startswith("{"):
                try:
                    info = json.loads(ln)
                    break
                except Exception:
                    info = None
        if not isinstance(info, dict) or not info.get("v"):
            return None
        payload = {"exe": os.path.basename(py), "size": st.st_size,
                   "mtime_ns": getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9)),
                   "binary_sha256": binary_sha, "info": info}
        return "runtime:" + _sha256_text(_canonical_json(payload))
    except Exception:
        return None

def _fingerprint_pinned_row(packages=None):
    """Repeat Phase A imports and hash all files from pinned distributions."""
    py = _active_python_path()
    if not py:
        return None
    packages = tuple(packages or _pinned_default_for())
    module_map = {
        p: _PINNED_IMPORT.get(str(p).strip().lower(), str(p).strip().lower())
        for p in packages
    }
    probe = (
        "import hashlib, importlib, importlib.metadata as md, json, os\n"
        "packages = %s\n"
        "module_map = %s\n"
        "out = {}\n"
        "for package in packages:\n"
        "    module_name = module_map[package]\n"
        "    importlib.import_module(module_name)\n"
        "    dist = md.distribution(package)\n"
        "    dist_files = dist.files\n"
        "    if not dist_files: raise RuntimeError('distribution files unavailable')\n"
        "    records = []\n"
        "    for rel in dist_files:\n"
        "        rel_text = str(rel).replace(chr(92), '/')\n"
        "        fp = str(dist.locate_file(rel))\n"
        "        if os.path.islink(fp) or not os.path.isfile(fp): raise RuntimeError('distribution file unavailable')\n"
        "        h = hashlib.sha256()\n"
        "        with open(fp, 'rb') as file_handle:\n"
        "            for chunk in iter(lambda: file_handle.read(1048576), b''): h.update(chunk)\n"
        "        records.append([rel_text, os.path.getsize(fp), h.hexdigest()])\n"
        "    out[package] = {'version': dist.version, 'module': module_name, 'files': sorted(records)}\n"
        "print(json.dumps(out, sort_keys=True))"
        % (repr(list(packages)), repr(module_map))
    )
    try:
        # Same normal import environment as the Phase A package checker.
        r = subprocess.run([py, "-c", probe], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        if getattr(r, "returncode", 0) != 0:
            return None
        info = None
        for ln in (r.stdout or "").splitlines():
            ln = ln.strip()
            if ln.startswith("{"):
                try:
                    info = json.loads(ln)
                    break
                except Exception:
                    info = None
        if not isinstance(info, dict) or set(info) != set(packages):
            return None
        return "pinned:" + _sha256_text(_canonical_json(info))
    except Exception:
        return None

def _winword_present():
    if shutil.which("winword") or shutil.which("winword.exe"):
        return True
    try:
        import winreg
        for hkey in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for sub in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\winword.exe",
                        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\winword.exe"):
                try:
                    with winreg.OpenKey(hkey, sub):
                        return True
                except Exception:
                    continue
    except Exception:
        pass
    return False


def _fingerprint_word_com():
    """Office/COM state is not cheaply fingerprintable; rerun the real checker."""
    if _target() != "win-x64":
        return "wordcom:not-applicable"
    return None

def _fingerprint_executable(name, candidates):
    """Hash the actual executable; distinguish absence from unreadable inputs."""
    import stat
    try:
        for candidate in candidates:
            path = candidate if os.path.lexists(candidate) else shutil.which(candidate)
            if not path:
                continue
            try:
                st = os.stat(path)
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(st.st_mode):
                return None
            return "%s:exe:%s:%d:%s" % (
                name, os.path.basename(path), st.st_size, _sha256_file(path))
        return "%s:absent" % name
    except Exception:
        return None

def _fingerprint_libreoffice():
    try:
        if _target() not in ("win-x64", "linux-x64"):
            return "libreoffice:not-applicable"
        return _fingerprint_executable("libreoffice", _soffice_candidates())
    except Exception:
        return None


def _fingerprint_powershell():
    try:
        if _target() != "win-x64":
            return "powershell:not-applicable"
        return _fingerprint_executable("powershell",
                                       ("powershell", "pwsh", "powershell.exe"))
    except Exception:
        return None


def _fingerprint_wscript():
    try:
        if _target() != "win-x64":
            return "wscript:not-applicable"
        return _fingerprint_executable("wscript", ("wscript.exe", "wscript"))
    except Exception:
        return None


def _fingerprint_grilling():
    try:
        _ensure_skill_path()
        import bootstrap
        root = bootstrap._resolve_root()
        manifest = bootstrap.read_manifest(root)
        if not manifest:
            return None
        gd = bootstrap.grilling_dir(root, manifest)
        if not gd:
            return None
        tree_fp = _tree_fingerprint(gd)
        if tree_fp is None:
            return None
        bootstrap_fp = _fingerprint_file_bytes(os.path.join(_SKILL_DIR, "bootstrap.py"))
        if bootstrap_fp is None:
            return None
        manifest_fp = _sha256_text(_canonical_json(manifest))
        return "grilling:" + _sha256_text(tree_fp + "|" + manifest_fp + "|" + bootstrap_fp)
    except Exception:
        return None

def _fingerprint_skills_row(detail, work):
    d = (detail or "").lower()
    if "self-skill" in d or "tz-rezultat-hz" in d:
        parts = [
            _fingerprint_file_bytes(os.path.join(_SKILL_DIR, "SKILL.md")),
            _fingerprint_file_bytes(os.path.join(_SKILL_DIR, "scripts", "preflight.py")),
        ]
        if any(part is None for part in parts):
            return None
        return "self-skill:" + ",".join(parts)
    skill_dir = _skill_dir_for("tz-1c-style", work)
    if skill_dir is None:
        return "tz-1c-style:missing"
    parts = [
        _fingerprint_file_bytes(os.path.join(skill_dir, "SKILL.md")),
        _fingerprint_file_bytes(os.path.join(skill_dir, "style-card.md")),
    ]
    if any(part is None for part in parts):
        return None
    return "tz-1c-style:" + ",".join(parts)

def _fingerprint_settings(work):
    fingerprint = _fingerprint_file_bytes(os.path.join(work, "settings.yaml"))
    return "settings:" + fingerprint if fingerprint is not None else None

def _fingerprint_format_agent(work):
    dst = os.path.join(work, "format-agent-skill")
    if os.path.lexists(dst):
        if not os.path.isdir(dst):
            return None
        fp = _tree_fingerprint(dst)
        return "format-agent:" + fp if fp is not None else None
    try:
        _ensure_skill_path()
        import bootstrap
        root = bootstrap._resolve_root()
        manifest = bootstrap.read_manifest(root)
        version = (manifest.get("active") or {}).get("python") if manifest else None
        src = os.path.join(root, version, "format-agent") if version else None
        if src and os.path.lexists(src):
            if not os.path.isdir(src):
                return None
            fp = _tree_fingerprint(src)
            return "format-agent:src:" + fp if fp is not None else None
    except Exception:
        return None
    return None

def _fingerprint_v8project(work):
    fingerprint = _fingerprint_file_bytes(os.path.join(work, "v8project.yaml"))
    return "v8project:" + fingerprint if fingerprint is not None else None

def _fingerprint_render():
    word_fp = _fingerprint_word_com()
    lo_fp = _fingerprint_libreoffice()
    if word_fp is None or lo_fp is None:
        return None
    return "render:" + _sha256_text(word_fp + "|" + lo_fp)

def _fingerprint_unica_plugin():
    """Hash actual plugin configuration, runtime manifest and bootstrap."""
    try:
        plugin_root, _manifest = _unica_plugin_root()
        if plugin_root is None:
            return "unica-plugin:absent"
        parts = []
        for component in (".mcp.json", "runtime-manifest.json"):
            path = os.path.join(plugin_root, component)
            if not os.path.lexists(path):
                parts.append(component + ":absent")
            elif not os.path.isfile(path):
                return None
            else:
                parts.append("%s:file:%s" % (component, _sha256_file(path)))
        target = _unica_target()
        bootstrap_path = _unica_bootstrap(plugin_root, target)
        if os.path.lexists(bootstrap_path) and not os.path.isfile(bootstrap_path):
            return None
        if os.path.isfile(bootstrap_path):
            parts.append("bootstrap:file:%s" % _sha256_file(bootstrap_path))
        else:
            parts.append("bootstrap:absent")
        return "unica-plugin:" + _sha256_text("|".join(parts))
    except Exception:
        return None

def _fingerprint_unica_bootstrap():
    try:
        plugin_root, _manifest = _unica_plugin_root()
        if plugin_root is None:
            return "unica-bootstrap:absent"
        bootstrap_path = _unica_bootstrap(plugin_root, _unica_target())
        if not os.path.lexists(bootstrap_path):
            return "unica-bootstrap:absent"
        if not os.path.isfile(bootstrap_path):
            return None
        st = os.stat(bootstrap_path)
        return "unica-bootstrap:file:%d:%s" % (st.st_size, _sha256_file(bootstrap_path))
    except Exception:
        return None

def _fingerprint_unica_runtime():
    """Fingerprint actual artifacts, manifest and .partial state."""
    import stat
    try:
        plugin_root, manifest = _unica_plugin_root()
        if plugin_root is None or manifest is None:
            return None
        target = _unica_target()
        runtime_base = _unica_runtime_base()
        manifest_fp = _fingerprint_file_bytes(
            os.path.join(plugin_root, "runtime-manifest.json"))
        if manifest_fp is None:
            return None
        artifacts = []
        for artifact, art in sorted((manifest.get("artifacts") or {}).items()):
            target_entry = (art.get("targets") or {}).get(target)
            if not target_entry:
                continue
            version = art.get("version")
            asset_sha = (target_entry.get("asset") or {}).get("sha256")
            artifact_dir = os.path.join(
                runtime_base, artifact, "%s--%s" % (version, asset_sha), target)
            file_rows = []
            for entry in (target_entry.get("files") or []):
                rel = entry.get("path")
                if not isinstance(rel, str) or not rel:
                    return None
                full_path = os.path.join(artifact_dir, rel)
                try:
                    file_stat = os.lstat(full_path)
                    if stat.S_ISLNK(file_stat.st_mode) or not stat.S_ISREG(file_stat.st_mode):
                        return None
                    actual = _sha256_file(full_path)
                except FileNotFoundError:
                    actual = "missing"
                except Exception:
                    return None
                file_rows.append([rel.replace(os.sep, "/"),
                                  entry.get("sha256"), actual])
            ready_fp = _fingerprint_file_bytes(
                os.path.join(artifact_dir, ".ready.json"))
            if ready_fp is None:
                return None
            artifacts.append([artifact, version, asset_sha, ready_fp, file_rows])
        partial = os.path.join(runtime_base, ".partial")
        try:
            os.lstat(partial)
        except FileNotFoundError:
            partial_fp = "absent"
        except Exception:
            return None
        else:
            partial_fp = _tree_fingerprint(partial)
            if partial_fp is None:
                return None
        payload = {"manifest": manifest_fp, "target": target,
                   "artifacts": artifacts, "partial": partial_fp}
        return "unica-runtime:" + _sha256_text(_canonical_json(payload))
    except Exception:
        return None

def _fingerprint_unica_link():
    cfg = os.path.expanduser(os.path.join("~", ".zcode", "cli", "config.json"))
    fingerprint = _fingerprint_file_bytes(cfg)
    return "unica-link:" + fingerprint if fingerprint is not None else None

def _check_input_fingerprint(row, work, harness=None):
    """Deterministic fingerprint of real inputs; None means revalidate."""
    name = (row.get("name") or "").lower()
    detail = row.get("detail") or ""
    try:
        if name == "харнесс":
            return _fingerprint_harness(harness or detail)
        if name == "runtime":
            return _fingerprint_runtime_row()
        if name == "pinned packages":
            packages = [part.strip() for part in detail.split(";") if part.strip()]
            return _fingerprint_pinned_row(packages or _pinned_default_for())
        if name == "word com":
            return _fingerprint_word_com()
        if name == "libreoffice":
            return _fingerprint_libreoffice()
        if name == "powershell":
            return _fingerprint_powershell()
        if name == "wscript":
            return _fingerprint_wscript()
        if name == "grilling":
            return _fingerprint_grilling()
        if name == "skills":
            return _fingerprint_skills_row(detail, work)
        if name == "settings":
            return _fingerprint_settings(work)
        if name == "format-agent":
            return _fingerprint_format_agent(work)
        if name == "рендер":
            return _fingerprint_render()
        if name in ("unica", "unica plugin"):
            return _fingerprint_unica_plugin()
        if name == "unica bootstrap":
            return _fingerprint_unica_bootstrap()
        if name == "unica runtime":
            return _fingerprint_unica_runtime()
        if name == "unica link":
            return _fingerprint_unica_link()
        if name == "unica v8project":
            return _fingerprint_v8project(work)
        return None
    except Exception:
        return None

def _session_bound_marker(name):
    # Session/live-state rows are never reused: they are revalidated in the
    # current process/session. "Unica warmup" is NOT a check — it is an
    # informational message and is excluded from the payload entirely.
    return "revalidate" if (name or "").lower() in (
        "unica session", "unica handshake") else "stable"


def _build_handoff_body(args, run_id=None):
    """Build handoff rows with unique transport IDs and stable logical names."""
    import secrets
    import datetime
    run_id = run_id or secrets.token_hex(16)
    created = datetime.datetime.now(datetime.timezone.utc)
    expires = created + datetime.timedelta(seconds=HANDOFF_MAX_TTL_SECONDS)
    work_sha = _work_root_sha256(args.work)
    host_sha = _host_fingerprint_sha256()
    deps_sha = _deps_sha256()
    build_sha = _build_sha256()
    harness = getattr(args, "harness", None)
    eligible = [
        result for result in _RESULTS
        if result["status"] not in (_DEFERRED, "ИНФОРМАЦИЯ")
        and (result.get("name") or "").lower() != "unica warmup"
    ]
    name_totals = {}
    for result in eligible:
        result_name = result.get("name") or ""
        name_totals[result_name] = name_totals.get(result_name, 0) + 1
    name_seen = {}
    used_ids = set()
    checks = []
    for result in eligible:
        check_name = result.get("name") or ""
        name_seen[check_name] = name_seen.get(check_name, 0) + 1
        occurrence = name_seen[check_name]
        candidate = (check_name if name_totals[check_name] == 1
                     else "%s#%d" % (check_name, occurrence))
        base_candidate = candidate
        collision = 1
        while candidate in used_ids:
            candidate = "%s~%d" % (base_candidate, collision)
            collision += 1
        used_ids.add(candidate)
        marker = _session_bound_marker(check_name)
        fingerprint = None
        if marker == "stable":
            fingerprint = _check_input_fingerprint(
                {"name": check_name, "status": result["status"],
                 "required": bool(result["required"]),
                 "detail": result.get("detail") or ""},
                args.work, harness=harness)
            if fingerprint is None:
                marker = "revalidate"
        row = {
            "id": candidate,
            "check_name": check_name,
            "verdict": result["status"],
            "requiredness": bool(result["required"]),
            "input_fingerprint": fingerprint or "",
            "marker": marker,
        }
        if marker == "stable" and check_name.lower() == "skills":
            row["hint"] = ("self-skill" if "tz-rezultat-hz" in (result.get("detail") or "")
                           else "tz-1c-style")
        if check_name.lower() == "pinned packages":
            row["hint"] = result.get("detail") or ""
        checks.append(row)
    body = {
        "schema": HANDOFF_SCHEMA,
        "run_id": run_id,
        "created_at_utc": _rfc3339(created),
        "expires_at_utc": _rfc3339(expires),
        "work_root_sha256": work_sha,
        "host_fingerprint_sha256": host_sha,
        "deps_sha256": deps_sha,
        "preflight_build_sha256": build_sha,
        "harness": harness or "",
        "checks": checks,
    }
    session_id = os.environ.get("ZCODE_SESSION_ID")
    if session_id:
        body["session_id_sha256"] = _sha256_text(session_id)
    body["payload_sha256"] = _sha256_text(_canonical_json({
        key: value for key, value in body.items() if key != "payload_sha256"}))
    return body, created, expires

def _write_handoff(body):
    """Atomic temp->fsync->rename write in a per-user temp dir. Best-effort
    restrictive permissions. Returns (ok, error_text)."""
    try:
        base = os.path.join(tempfile.gettempdir(), "tz-rezultat-hz",
                            "preflight", body["run_id"])
        os.makedirs(base, mode=0o700)
        try:
            os.chmod(base, 0o700)
        except Exception:
            pass
        target = os.path.join(base, "phase-a.json")
        tmp_fd, tmp_path = tempfile.mkstemp(prefix=".phase-a-", dir=base)
        try:
            with os.fdopen(tmp_fd, "wb") as f:
                f.write(json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            try:
                os.chmod(tmp_path, 0o600)
            except Exception:
                pass
            os.rename(tmp_path, target)
        finally:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
        return True, None
    except Exception as e:
        return False, "запись handoff не удалась: %s" % str(e)[:160]


def _emit_handoff(args):
    """Phase A only: build + write + emit the single machine line.
    Returns (ok, error_text)."""
    try:
        body, created, expires = _build_handoff_body(args)
        ok, err = _write_handoff(body)
        if not ok:
            return False, err
        print("[PHASE_A_HANDOFF] run_id=%s expires_at_utc=%s"
              % (body["run_id"], body["expires_at_utc"]))
        return True, None
    except Exception as e:
        return False, "handoff: %s" % str(e)[:160]


def _validate_handoff(run_id, work):
    """Returns (kind, payload_or_error). kind: ok | malformed | missing |
    checksum | expired | future | work | host | deps | build."""
    import datetime
    if not run_id or not _HANDOFF_RUN_RE.fullmatch(run_id):
        return "malformed", "run_id не в формате 32-символьного lowercase hex"
    path = _handoff_sidecar_path(run_id)
    if not os.path.isfile(path):
        return "missing", "файл handoff отсутствует"
    try:
        with open(path, "rb") as f:
            raw = f.read()
        payload = json.loads(raw.decode("utf-8"))
    except Exception as e:
        return "malformed", "handoff не читается (JSON некорректен): %s" % str(e)[:120]
    if not isinstance(payload, dict):
        return "malformed", "handoff — не JSON-объект"
    if payload.get("schema") != HANDOFF_SCHEMA:
        return "malformed", "неподдерживаемая схема handoff: %s" % payload.get("schema")
    if payload.get("run_id") != run_id:
        return "malformed", "run_id в файле отличается от переданного"
    body_copy = {k: v for k, v in payload.items() if k != "payload_sha256"}
    if _sha256_text(_canonical_json(body_copy)) != payload.get("payload_sha256"):
        return "checksum", "payload_sha256 не совпадает (файл повреждён или изменён)"
    for key in ("created_at_utc", "expires_at_utc", "work_root_sha256",
                "host_fingerprint_sha256", "deps_sha256",
                "preflight_build_sha256"):
        if not isinstance(payload.get(key), str) or not payload[key]:
            return "malformed", "поле %s отсутствует или не является строкой" % key
    for key in ("work_root_sha256", "host_fingerprint_sha256",
                "deps_sha256", "preflight_build_sha256", "payload_sha256"):
        if not isinstance(payload.get(key), str) or not re.fullmatch(r"[0-9a-f]{64}", payload[key]):
            return "malformed", "поле %s должно быть SHA-256 hex64" % key
    stamp_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    if (not stamp_re.fullmatch(payload["created_at_utc"])
            or not stamp_re.fullmatch(payload["expires_at_utc"])):
        return "malformed", "created/expires_at_utc должны быть RFC3339 UTC с суффиксом Z"
    try:
        created = datetime.datetime.strptime(
            payload["created_at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        expires = datetime.datetime.strptime(
            payload["expires_at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return "malformed", "created/expires_at_utc не читаются"
    checks = payload.get("checks")
    if not isinstance(checks, list):
        return "malformed", "поле checks отсутствует или не является списком"
    ids = set()
    for row in checks:
        if not isinstance(row, dict):
            return "malformed", "строка checks — не объект"
        if not isinstance(row.get("id"), str) or not row.get("id"):
            return "malformed", "строка checks: нет id"
        if not isinstance(row.get("verdict"), str) or not row.get("verdict"):
            return "malformed", "строка checks: нет verdict"
        if not isinstance(row.get("requiredness"), bool):
            return "malformed", "строка checks: requiredness должен быть bool"
        if not isinstance(row.get("input_fingerprint"), str):
            return "malformed", "строка checks: input_fingerprint должен быть строкой"
        if row.get("marker") not in ("stable", "revalidate"):
            return "malformed", "строка checks: неизвестный marker"
        if "check_name" in row and (
                not isinstance(row.get("check_name"), str) or not row.get("check_name")):
            return "malformed", "строка checks: check_name должен быть непустой строкой"
        if row["marker"] == "stable" and not row.get("input_fingerprint"):
            return "malformed", "stable-строка checks не содержит input_fingerprint"
        if row["id"] in ids:
            return "malformed", "дубликат id строки checks: %s" % row["id"]
        ids.add(row["id"])
    now = datetime.datetime.now(datetime.timezone.utc)
    if created > now + datetime.timedelta(seconds=5):
        return "future", "created_at_utc в будущем"
    if expires <= created:
        return "malformed", "expires_at_utc не строго больше created_at_utc"
    if (expires - created).total_seconds() > HANDOFF_MAX_TTL_SECONDS:
        return "malformed", "интервал TTL превышает %d секунд" % HANDOFF_MAX_TTL_SECONDS
    if now >= expires:
        return "expired", "handoff истёк (expires_at_utc=%s)" % payload.get("expires_at_utc")
    if payload.get("work_root_sha256") != _work_root_sha256(work):
        return "work", "рабочая папка не совпадает с Phase A"
    if payload.get("host_fingerprint_sha256") != _host_fingerprint_sha256():
        return "host", "хост не совпадает с Phase A (платформа/интерпретатор)"
    if payload.get("deps_sha256") != _deps_sha256():
        return "deps", "deps.yaml/шаблон изменились с Phase A"
    if payload.get("preflight_build_sha256") != _build_sha256():
        return "build", "реализация Preflight изменилась с Phase A"
    return "ok", payload


def _session_mismatch_flag(payload):
    current_sid = os.environ.get("ZCODE_SESSION_ID")
    stored = payload.get("session_id_sha256")
    return bool(stored) and (not current_sid
                             or _sha256_text(current_sid) != stored)


def _row_synthetic(row, harness):
    return {"name": row.get("check_name") or row.get("id", ""),
            "status": row.get("verdict"),
            "required": bool(row.get("requiredness")),
            "detail": row.get("hint") or ""}

def _reuse_stable_rows(payload, work=None, harness=None):
    """Reuse stable rows only when their real inputs still match."""
    reused = 0
    skipped = []
    session_mismatch = _session_mismatch_flag(payload)
    harness = harness if harness is not None else payload.get("harness")
    work = work if work is not None else ""
    for row in payload.get("checks", []):
        if not isinstance(row, dict):
            continue
        marker = row.get("marker")
        verdict = row.get("verdict")
        if marker != "stable" or verdict not in (_OK, _WARN, _NOT_APPLICABLE, _FIXED):
            continue
        expected = _check_input_fingerprint(
            _row_synthetic(row, harness), work, harness=harness)
        if expected is None or expected != row.get("input_fingerprint"):
            skipped.append(row.get("id") or "?")
            continue
        check_name = row.get("check_name") or row.get("id")
        print("[%s] %s: (reused from Phase A, same run)" % (verdict, check_name))
        _register(verdict, check_name, bool(row.get("requiredness")))
        reused += 1
    return reused, session_mismatch, skipped

def _revalidate_session_bound(work):
    """Валидирует session-bound строки свежим вызовом (всегда)."""
    # чекер печатает строки сам (через _line) — не повторяем печать
    return _check_unica_session(work)


def _revalidate_row(row, work, harness=None):
    """Run the matching checker; success requires a freshly registered result."""
    name = (row.get("check_name") or row.get("id") or "").lower().strip()
    before = len(_RESULTS)
    try:
        if name == "settings":
            check_settings(work)
        elif name == "runtime":
            _runtime_python_slice()
        elif name == "pinned packages":
            hint = row.get("hint") or ""
            packages = [part.strip() for part in str(hint).split(";") if part.strip()]
            _pinned_probe_slice(py=_active_python_path(),
                                packages=packages or _pinned_default_for())
        elif name == "unica runtime":
            _check_unica_runtime_row(work)
        elif name == "unica v8project":
            _check_unica_v8project(work)
        elif name == "unica session":
            _check_unica_session(work)
        elif name == "unica handshake":
            plugin_root, _manifest = _unica_plugin_root()
            if plugin_root is None:
                _line(_FAIL, "Unica handshake", "кэш плагина не найден")
            else:
                _check_unica_handshake(plugin_root, _unica_target())
        elif name == "grilling":
            _grilling_runtime_check()
        elif name == "word com":
            check_word_com()
        elif name == "libreoffice":
            check_libreoffice()
        elif name == "powershell":
            check_powershell()
        elif name == "wscript":
            check_wscript()
        else:
            return False
    except Exception:
        return False
    fresh = [result for result in _RESULTS[before:]
             if (result.get("name") or "").lower().strip() == name]
    if not fresh:
        return False
    for result in fresh:
        result["required"] = bool(row.get("requiredness"))
    return True

def _phase_b_handoff(args):
    """Consume same-run Phase A evidence; required stale rows block Phase B."""
    run_id = args.run_id
    kind, payload_or_error = _validate_handoff(run_id, args.work)
    if kind != "ok":
        _line(_FAIL, "handoff", "%s (%s)" % (kind, payload_or_error), user_message=False)
        _line("ДЕЙСТВИЕ", "",
              "агент: повторить Phase A (--phase A) и передать --run-id в Phase B; "
              "handoff невалидный — не принимай Phase A за PASS")
        return False
    payload = payload_or_error
    session_mismatch = _session_mismatch_flag(payload)
    harness = payload.get("harness")
    work = args.work
    reused = 0
    revalidated = 0
    skipped = []
    revalidated_groups = set()
    for row in payload.get("checks", []):
        if not isinstance(row, dict):
            continue
        check_name = row.get("check_name") or row.get("id") or "?"
        verdict = row.get("verdict")
        required = bool(row.get("requiredness"))
        marker = row.get("marker")
        # A single runtime checker may emit several rows for one dependency.
        if check_name in revalidated_groups:
            continue
        if marker == "stable" and verdict in (_OK, _WARN, _NOT_APPLICABLE, _FIXED):
            expected = _check_input_fingerprint(
                _row_synthetic(row, harness), work, harness=harness)
            if expected is not None and expected == row.get("input_fingerprint"):
                print("[%s] %s: (reused from Phase A, same run)" % (verdict, check_name))
                _register(verdict, check_name, required)
                reused += 1
                continue
        if _revalidate_row(row, work, harness):
            revalidated += 1
            if check_name == "Unica runtime":
                revalidated_groups.add(check_name)
            continue
        skipped.append(row.get("id") or check_name)
        _line(_INCOMPLETE, check_name,
              "перепроверка невозможна: fingerprint изменился или источник непроверяем",
              required=required)
    if session_mismatch:
        print("Сессия изменилась с Phase A — session-bound результаты перепроверены; "
              "стабильные строки сохранены")
    print("Phase A rows reused (same run): %d" % reused)
    if revalidated:
        print("Phase A rows revalidated (same run): %d" % revalidated)
    if skipped:
        print("Phase A rows not reusable (no re-check mechanism): %s" % ", ".join(skipped))
    blocking = _blocking_results()
    if blocking:
        _line(_INCOMPLETE, "handoff",
              "обязательным результатам не удалось переподтвердить — Phase B остановлена: "
              "%s" % ", ".join("%s[%s]" % (item["name"], item["status"])
                                for item in blocking[:5]),
              required=True)
        _line("ДЕЙСТВИЕ", "",
              "агент: привести проект к готовности (см. результаты выше), "
              "повторить Phase A и пройти handoff снова")
        return False
    if reused == 0 and revalidated == 0 and skipped:
        _line("ИНФОРМАЦИЯ", "handoff",
              "Phase A строки не переиспользованы и не перепроверены — "
              "Phase B не заявляет готовность сверх того, что перепроверено",
              required=False)
    return True

def _main_body(args):
    # R1/W02: check_write ДО внешних/процессовых зависимостей и
    # deps-dispatch (Unica/рендер/COM), зависящих от рабочей папки.
    ok = check_write(args.work)
    if not ok:
        return
    phase = getattr(args, "phase", "all")
    if phase in ("all", "A"):
        check_harness(args.harness)
    # W06: Phase B with --run-id consumes the same-run handoff BEFORE any
    # further check: stable rows are reused, session-bound rows revalidated.
    # Invalid handoff → abort immediately (exit 1, rerun Phase A).
    if phase == "B" and getattr(args, "run_id", None):
        consumed = _phase_b_handoff(args)
        if not consumed:
            return
    # Порядок проверок задаёт references/deps.yaml (фаза A/B по шаблону).
    # Первая строка — unica MCP plugin: регистрация, handshake и живая сессия.
    # Индекс прогревает агент первым живым unica.search после preflight.
    check_deps(args.work, phase=phase)
    if phase in ("all", "A"):
        _check_renderer_verdict()
        check_settings(args.work)
    if phase == "A":
        check_format_agent(args.work, require_work_copy=False)
    if phase in ("all", "B"):
        check_format_agent(args.work, require_work_copy=True)
        check_projects(args.work)
        # раскладка образцов: строки уже напечатаны внутри (_line печатает
        # сразу)
        check_samples_layout(args.work, read_only=(phase in ("B", "all")))
        _ensure_skill_path()
        import check_layout
        if os.path.exists(os.path.join(args.work, "projects")):
            check_layout.OUT.clear()
            layout_ok = True
            for name in sorted(os.listdir(os.path.join(args.work, "projects"))):
                p = os.path.join(args.work, "projects", name)
                if os.path.isdir(p):
                    layout_ok = check_layout.check_project(
                        p, args.work, read_only=(phase in ("B", "all"))) and layout_ok
            for _ln in check_layout.OUT:
                print(_ln)
            if not layout_ok:
                _register(_FAIL, "раскладка проектов", required=True)
                emit_user_message("project_layout_invalid")
    # W06: emit the same-run handoff for Phase B in a separate process.
    # Running only on a clean Phase A path (no blockers); failure is fail-closed.
    if phase == "A" and not _blocking_results():
        global _HANDOFF_STATE, _HANDOFF_ERROR
        ok, err = _emit_handoff(args)
        if ok:
            _HANDOFF_STATE = "ok"
        else:
            _HANDOFF_STATE = "fail"
            _HANDOFF_ERROR = err or "handoff не записан"
            _line(_FAIL, "handoff", _HANDOFF_ERROR, user_message=False)


if __name__ == "__main__":
    main()
