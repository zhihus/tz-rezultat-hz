#!/usr/bin/env python3
"""Build the curated, installable tz-rezultat-hz source archive."""
from __future__ import annotations
import argparse, os, re, stat, subprocess, sys, zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SKILL_PREFIX = ".zcode/skills/tz-rezultat-hz/"
ALLOWED_ROOT_FILES = {
    ".gitignore", ".gitattributes", "LICENSE", "README.md", "README.ru.md",
    "THIRD-PARTY.md", "docs/process-ru.md",
    "docs/project-boundaries-and-publication.md", "tests/test_bootstrap.py",
}
REQUIRED_FILES = {
    ".zcode/skills/tz-rezultat-hz/SKILL.md",
    ".zcode/skills/tz-rezultat-hz/bootstrap.ps1",
    ".zcode/skills/tz-rezultat-hz/bootstrap.py",
    ".zcode/skills/tz-rezultat-hz/bootstrap.sh",
    ".zcode/skills/tz-rezultat-hz/components.ru.md",
    ".zcode/skills/tz-rezultat-hz/scripts/requirements.txt",
}
VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-(?:alpha|beta|rc)\.[0-9]+)?\Z")
FORBIDDEN_PARTS = {"temp", ".staging", "__pycache__"}
FORBIDDEN_SUFFIXES = {".pyc", ".log"}

def fail(message: str) -> "NoReturn":
    raise SystemExit(f"ERROR: {message}")

def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        fail(f"git {' '.join(args)} failed: {exc}")

def select_files() -> list[str]:
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    tracked = [os.fsdecode(item) for item in raw.split(b"\0") if item]
    selected = []
    for name in tracked:
        path = PurePosixPath(name.replace("\\", "/"))
        if name.startswith(SKILL_PREFIX) or name in ALLOWED_ROOT_FILES:
            if any(part in FORBIDDEN_PARTS for part in path.parts) or path.suffix.lower() in FORBIDDEN_SUFFIXES:
                fail(f"forbidden path in release allowlist: {name}")
            source = ROOT.joinpath(*path.parts)
            if not source.is_file() or source.is_symlink():
                fail(f"release file is missing or not a regular file: {name}")
            selected.append(name)
    missing = sorted(REQUIRED_FILES - set(selected))
    if missing:
        fail("required product files are missing: " + ", ".join(missing))
    return sorted(selected)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="release tag; must equal v<VERSION>")
    parser.add_argument("--output", help="output ZIP path")
    args = parser.parse_args()
    version = (ROOT / "VERSION").read_text(encoding="ascii").strip()
    if not VERSION_RE.fullmatch(version):
        fail(f"invalid VERSION: {version!r}")
    tag = args.tag or ""
    if tag and tag != f"v{version}":
        fail(f"tag {tag!r} does not match VERSION {version!r}")
    if tag:
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
        header = f"## [{version}]"
        try:
            start = changelog.index(header) + 1
        except ValueError:
            fail(f"CHANGELOG.md has no section {header}")
        notes = []
        for line in changelog[start:]:
            if line.startswith("## ["):
                break
            notes.append(line)
        if not any(line.strip() for line in notes):
            fail(f"CHANGELOG.md section {header} is empty")
    commit = git("rev-parse", "HEAD")
    selected = select_files()
    output = Path(args.output) if args.output else ROOT / "dist" / f"tz-rezultat-hz-v{version}.zip"
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    archive_root = "tz-rezultat-hz"
    metadata = (
        f"version: {version}\n"
        f"source_commit: {commit}\n"
        f"tag: {tag or 'local-build'}\n"
    )
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        entries = [(name, ROOT.joinpath(*PurePosixPath(name).parts).read_bytes()) for name in selected]
        entries.extend([("VERSION", version.encode("ascii") + b"\n"), ("BUILD-INFO.txt", metadata.encode("utf-8"))])
        for name, content in entries:
            source = ROOT.joinpath(*PurePosixPath(name).parts)
            mode = stat.S_IMODE(source.stat().st_mode) if source.exists() else 0o644
            info = zipfile.ZipInfo(f"{archive_root}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, content)
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            fail("archive contains duplicate paths")
        if f"{archive_root}/VERSION" not in names or f"{archive_root}/BUILD-INFO.txt" not in names:
            fail("archive metadata is missing")
        if any("/openspec/" in f"/{n}" or "/PUBLISHING.md" in f"/{n}" for n in names):
            fail("archive contains development-only files")
    print(f"Created {output}")
    print(f"Version: {version}; source commit: {commit}; files: {len(selected) + 2}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
