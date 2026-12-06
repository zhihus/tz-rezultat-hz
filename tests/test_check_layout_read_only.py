# -*- coding: utf-8 -*-
"""W08: project layout verification must be strictly read-only."""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    ROOT, ".zcode", "skills", "tz-rezultat-hz", "scripts"))

import check_layout  # noqa: E402


def make_project():
    work = tempfile.mkdtemp(prefix="layout-readonly-")
    project = os.path.join(work, "projects", "demo")
    os.makedirs(project)
    for name in sorted(check_layout.ROOT_DIRS):
        os.makedirs(os.path.join(project, name), exist_ok=True)
    return work, project


def run(name, condition):
    print("[{}] {}".format("PASS" if condition else "FAIL", name))
    if not condition:
        raise AssertionError(name)


# Missing standard directories are reported; none are created.
work = tempfile.mkdtemp(prefix="layout-missing-roots-")
project = os.path.join(work, "projects", "demo")
os.makedirs(project)
result = check_layout.check_project(project, work, read_only=True)
run("missing-roots-fail", result is False)
run("missing-roots-not-created",
    all(not os.path.exists(os.path.join(project, name))
        for name in check_layout.ROOT_DIRS))

# An unexpected project-root file is reported but is not moved to temp/.
work, project = make_project()
stray = os.path.join(project, "notes.txt")
with open(stray, "w", encoding="utf-8") as stream:
    stream.write("keep")
result = check_layout.check_project(project, work, read_only=True)
run("stray-root-file-fails", result is False)
run("stray-root-file-not-moved",
    os.path.isfile(stray)
    and not os.path.exists(os.path.join(work, "temp", "demo", "notes.txt")))

# Older final documents are not archived during read-only verification.
work, project = make_project()
tz = os.path.join(project, "тз", "APP")
os.makedirs(tz)
old_file = os.path.join(tz, "Demo_ТЗ_APP_V1.docx")
new_file = os.path.join(tz, "Demo_ТЗ_APP_V2.docx")
for path in (old_file, new_file):
    with open(path, "wb") as stream:
        stream.write(b"docx")
result = check_layout.check_project(project, work, read_only=True)
archive_old = os.path.join(project, "версии", "APP", "версия-1",
                           os.path.basename(old_file))
run("old-version-transfer-is-blocking", result is False)
run("old-version-not-moved",
    os.path.isfile(old_file) and not os.path.exists(archive_old))

# A newer document in the archive is not promoted into the current tз/ folder.
work, project = make_project()
tz = os.path.join(project, "тз", "APP")
archive = os.path.join(project, "версии", "APP", "версия-2")
os.makedirs(tz)
os.makedirs(archive)
current_file = os.path.join(tz, "Demo_TZ_APP_V1.docx")
newer_file = os.path.join(archive, "Demo_TZ_APP_V2.docx")
for path in (current_file, newer_file):
    with open(path, "wb") as stream:
        stream.write(b"docx")
result = check_layout.check_project(project, work, read_only=True)
run("newer-archive-promotion-is-blocking", result is False)
run("newer-archive-not-moved",
    os.path.isfile(newer_file)
    and not os.path.exists(os.path.join(tz, os.path.basename(newer_file))))

print("ИТОГ: PASS (8/8)")
