# -*- coding: utf-8 -*-
"""Тесты формата приобретения format-agent из upstream (change
format-agent-upstream): пин коммита, пин контент-хэша с нормализацией
CRLF→LF, точный состав 33 файлов и путей, отказ при лишнем/отсутствующем
файле, отказ при расхождении хэша, идемпотентность, понятная ошибка без
сети, URL выводится из пина коммита.

Порядок: сначала негативы (отказы), затем позитивы.
Сеть не требуется: загрузчик инъектируется, механизмы проверяются на
синтетическом дереве; подлинное содержимое сверяется с доверенным
локальным бандлом, если он есть (в свежем клоне его нет — тогда только
константы пина).
"""
import hashlib
import os
import shutil
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.join(HERE, "..", ".zcode", "skills", "tz-rezultat-hz")
sys.path.insert(0, os.path.abspath(SKILL_DIR))

import bootstrap  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


# --- синтетический набор (для механизмов; не совпадает с реальным пином) ---
SYN_FILES = ["main.py", "requirements.txt", "core/__init__.py", "core/a.py"]
SYN_BODY = {
    "main.py": b"print('hi')\n",
    "requirements.txt": b"docx\n",
    "core/__init__.py": b"\n",
    "core/a.py": b"X = 1\n",
}


def make_tree(root, newline=b"\n"):
    for rel, body in SYN_BODY.items():
        p = os.path.join(root, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body.replace(b"\n", newline))


def syn_pin(tree):
    return bootstrap._fa_content_sha256(tree, SYN_FILES)


# ===========================================================================
# НЕГАТИВЫ (отказы) — сначала
# ===========================================================================

# N1: отсутствующий пиннутый файл → отказ с именем пути
t = tempfile.mkdtemp(prefix="fa-up-missing-")
make_tree(t)
pin = syn_pin(t)
os.remove(os.path.join(t, "core", "a.py"))
ok, detail = bootstrap.verify_format_agent(t, files=SYN_FILES, pin=pin)
run("N1 missing pinned file → abort naming path",
    (not ok) and "отсутствует" in detail and "core/a.py" in detail)

# N2: лишний файл → отказ с именем пути
t = tempfile.mkdtemp(prefix="fa-up-extra-")
make_tree(t)
with open(os.path.join(t, "core", "evil.py"), "wb") as f:
    f.write(b"backdoor\n")
ok, detail = bootstrap.verify_format_agent(t, files=SYN_FILES, pin=syn_pin(t))
run("N2 extra file → abort naming path",
    (not ok) and "лишний" in detail and "core/evil.py" in detail)

# N3: расхождение контент-хэша (правлен один байт) → отказ
t = tempfile.mkdtemp(prefix="fa-up-hash-")
make_tree(t)
good = syn_pin(t)
with open(os.path.join(t, "core", "a.py"), "wb") as f:
    f.write(b"X = 2\n")  # было X = 1
ok, detail = bootstrap.verify_format_agent(t, files=SYN_FILES, pin=good)
run("N3 content hash mismatch → abort",
    (not ok) and ("хэш" in detail) and (good[:8] in detail))

# N4: отсутствие сети → понятная ошибка с именем коммита, без traceback
t = tempfile.mkdtemp(prefix="fa-up-offline-")
root, ver = t, os.path.join(t, "py31118-20261124")
os.makedirs(ver)


def dead_downloader(url, dst):
    raise RuntimeError("curl: (6) Could not resolve host")


ok, detail = bootstrap.fetch_format_agent(root, ver, downloader=dead_downloader,
                                          files=SYN_FILES, pin="0" * 64)
run("N4 offline → clear error naming pinned commit",
    (not ok) and (bootstrap.FA_COMMIT[:12] in detail) and ("Traceback" not in detail))

# N5: URL выводится из запиненного коммита, не из ветки/latest
run("N5 archive URL is the pinned commit, not a branch/latest",
    bootstrap.FA_ARCHIVE_URL ==
    "https://github.com/KaguraNanaga/format-agent-skill/archive/"
    "8dd726caba43953579d386339765b9613ca6bd58.tar.gz"
    and not any(x in bootstrap.FA_ARCHIVE_URL
                for x in ("/main", "/master", "latest", "refs/heads")))

# N6: fetch с битым архивом (внутри хэш не тот) → отказ, ничего не ставит
t = tempfile.mkdtemp(prefix="fa-up-badtar-")
root, ver = t, os.path.join(t, "ver")
os.makedirs(ver)
srctree = os.path.join(t, "src")
os.makedirs(srctree)
make_tree(srctree)
good = syn_pin(srctree)
with open(os.path.join(srctree, "core", "a.py"), "wb") as f:
    f.write(b"X = 999\n")  # ломаем контент внутри архива
tarp = os.path.join(t, "fa.tar.gz")
with tarfile.open(tarp, "w:gz") as tf:
    tf.add(srctree, arcname="format-agent-skill-8dd726ca")


def local_downloader(url, dst):
    shutil.copy2(tarp, dst)


ok, detail = bootstrap.fetch_format_agent(root, ver, downloader=local_downloader,
                                          files=SYN_FILES, pin=good)
run("N6 archive with wrong content → abort, nothing installed",
    (not ok) and (not os.path.isdir(os.path.join(ver, "format-agent"))))


# ===========================================================================
# ПОЗИТИВЫ
# ===========================================================================

# P1: константы пина
run("P1 pinned commit constant",
    bootstrap.FA_COMMIT == "8dd726caba43953579d386339765b9613ca6bd58")
run("P1 pinned content hash constant",
    bootstrap.FA_CONTENT_SHA256 ==
    "218ee326c08fee9bbd46519bdb50df9f66e34b0e6742822f1e69e91096c8ff7f")
run("P1 pinned set is exactly 33 files",
    len(bootstrap.FA_FILES) == 33 and len(set(bootstrap.FA_FILES)) == 33
    and "main.py" in bootstrap.FA_FILES
    and "requirements.txt" in bootstrap.FA_FILES
    and "core/__init__.py" in bootstrap.FA_FILES)

# P2: нормализация переводов строк — LF и CRLF дают один хэш
lf = tempfile.mkdtemp(prefix="fa-up-lf-")
crlf = tempfile.mkdtemp(prefix="fa-up-crlf-")
make_tree(lf, b"\n")
make_tree(crlf, b"\r\n")
run("P2 LF and CRLF content hash equal",
    bootstrap._fa_content_sha256(lf, SYN_FILES)
    == bootstrap._fa_content_sha256(crlf, SYN_FILES))

# P3: хэш-вектор (путь + нормализованное содержимое) — независимая проверка
t = tempfile.mkdtemp(prefix="fa-up-vec-")
os.makedirs(t, exist_ok=True)
with open(os.path.join(t, "main.py"), "wb") as f:
    f.write(b"x=1\r\n")  # CRLF → нормализуется в LF
h = hashlib.sha256()
h.update(b"main.py")
h.update(hashlib.sha256(b"x=1\n").hexdigest().encode())
run("P3 hash vector = path + LF-normalized content",
    bootstrap._fa_content_sha256(t, ["main.py"]) == h.hexdigest())

# P4: точный набор → проверка проходит
t = tempfile.mkdtemp(prefix="fa-up-exact-")
make_tree(t)
pin = syn_pin(t)
ok, detail = bootstrap.verify_format_agent(t, files=SYN_FILES, pin=pin)
run("P4 exact set + hash → verified", ok and detail == pin)

# P5: fetch устанавливает набор и повторно НЕ скачивает (идемпотентность)
t = tempfile.mkdtemp(prefix="fa-up-idem-")
root, ver = t, os.path.join(t, "ver")
os.makedirs(ver)
srctree = os.path.join(t, "src")
os.makedirs(srctree)
make_tree(srctree)
pin = syn_pin(srctree)
tarp = os.path.join(t, "fa2.tar.gz")
with tarfile.open(tarp, "w:gz") as tf:
    tf.add(srctree, arcname="fmt-agent")
calls = []


def counting_downloader(url, dst):
    calls.append(url)
    shutil.copy2(tarp, dst)


ok1, d1 = bootstrap.fetch_format_agent(root, ver, downloader=counting_downloader,
                                       files=SYN_FILES, pin=pin)
ok2, d2 = bootstrap.fetch_format_agent(root, ver, downloader=counting_downloader,
                                       files=SYN_FILES, pin=pin)
run("P5 first fetch installs the set", ok1 and os.path.isdir(os.path.join(ver, "format-agent")))
run("P5 second fetch is idempotent (no re-download)",
    ok2 and len(calls) == 1)

# P6: подлинное содержимое (доверенный локальный бандл) сходится с пином
bundle = bootstrap._BUNDLE_FA
if os.path.isdir(bundle) and os.path.isdir(os.path.join(bundle, "core")):
    # локальный бандл мог быть исполнен → есть core/__pycache__; набор —
    # это исходники, кэш байткода не входит (ignore_pycache)
    ok, detail = bootstrap.verify_format_agent(bundle, ignore_pycache=True)
    run("P6 trusted local bundle matches the pinned set+hash", ok)
else:
    print("[SKIP] локальный бандл отсутствует (свежий клон) — только константы пина")

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)
