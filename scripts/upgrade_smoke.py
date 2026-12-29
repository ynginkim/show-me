#!/usr/bin/env python3
"""Exercise the documented project upgrade in a fresh, disposable directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from install_smoke import inspect_install

ROOT = Path(__file__).resolve().parents[1]
LEGACY = "f2a98f6f88d933a485ae040c672e651d5cc44f34"  # last main with show-me-mode


def upgrade(tmp):
    previous = tmp / "previous"
    project = tmp / "project"
    project.mkdir()
    archive = tmp / "previous.tar"
    subprocess.run(["git", "archive", "-o", archive, LEGACY, "skills"], cwd=ROOT, check=True)
    previous.mkdir()
    subprocess.run(["tar", "-xf", archive, "-C", previous], check=True)

    def skills(*args):
        subprocess.run(["npx", "--yes", "skills@1.7.4", *args, "-y"], cwd=project, check=True)

    def lock():
        return json.loads((project / "skills-lock.json").read_text())["skills"]

    agents = project / ".agents/skills"
    claude = project / ".claude/skills"
    skills("add", previous, "-a", "claude-code", "-a", "codex")
    inspect_install(previous, project)
    if "show-me-mode" not in lock():
        raise ValueError("legacy installation missing")
    skills("add", ROOT, "-a", "claude-code", "-a", "codex")
    if not all((base / "pt-mode/SKILL.md").is_file() for base in (agents, claude)):
        raise ValueError("replacement missing before removal")
    expected = lock()
    if "show-me-mode" in expected:
        expected.pop("show-me-mode")
        skills("remove", "show-me-mode")
    if lock() != expected or "pt-mode" not in expected:
        raise ValueError("unexpected lockfile changes")
    for base in (agents, claude):
        old = base / "show-me-mode"
        if old.exists() or old.is_symlink():
            raise ValueError(f"legacy entry remains: {old}")
    result = inspect_install(ROOT, project)
    print(f"ok: upgraded to {result['skill_count']} skills; legacy entry removed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="show-me-upgrade-") as folder:
        upgrade(Path(folder))
