"""Smoke tests for the curated release archive builder."""
import subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts" / "build_release.py"

def test_release_archive():
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "package.zip"
        subprocess.run([sys.executable, str(BUILDER), "--output", str(output)], cwd=ROOT, check=True)
        with zipfile.ZipFile(output) as archive:
            names = set(archive.namelist())
            p = "tz-rezultat-hz/"
            for item in (".zcode/skills/tz-rezultat-hz/SKILL.md",
                         ".zcode/skills/tz-rezultat-hz/bootstrap.py",
                         "README.ru.md", "VERSION", "BUILD-INFO.txt"):
                assert p + item in names, item
            for forbidden in ("/openspec/", "/PUBLISHING.md", "/AGENTS.md", "/конвейер/"):
                assert not any(forbidden in name for name in names), forbidden
            info = archive.read(p + "BUILD-INFO.txt").decode()
            version = archive.read(p + "VERSION").decode().strip()
            assert f"version: {version}" in info
            assert "source_commit: " in info

if __name__ == "__main__":
    test_release_archive()
    print("Release archive tests: PASS")
