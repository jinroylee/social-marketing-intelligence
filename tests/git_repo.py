"""A small synthetic Git repository for tests of the repository checks."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.repository import git


class Repo:
    """A repository at ``path`` with one commit of ``files``; ``base`` is the ID of that commit."""

    def __init__(self, path: Path, files: dict[str, str | bytes] | None = None):
        self.path = path
        path.mkdir()
        subprocess.run([shutil.which('git') or 'git', 'init', '-q', str(path)], check=True)
        git(path, 'config', 'user.email', 'fixture@example.invalid')
        git(path, 'config', 'user.name', 'Synthetic fixture')
        for name, data in (files or {'tests/test_case.py': 'def test_case():\n    assert x == 1\n'}).items():
            self.write(name, data)
        self.base = self.commit()

    def write(self, name: str, data: str | bytes | None) -> Path:
        """Write one file and return its path; ``None`` removes the file."""
        path = self.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if data is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(data.encode() if isinstance(data, str) else data)
        return path

    def commit(self) -> str:
        """Commit every change and return the commit ID."""
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-qm', 'synthetic fixture')
        return git(self.path, 'rev-parse', 'HEAD').decode().strip()
