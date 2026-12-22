import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


@pytest.fixture
def repo_root() -> Path:
    return ROOT


@pytest.fixture
def root_copy(tmp_path: Path) -> Path:
    """A disposable copy of templates/skills/scripts for tests that write templates."""
    import shutil

    dest = tmp_path / "moonlander"
    for name in ("templates", "skills", "scripts"):
        shutil.copytree(ROOT / name, dest / name, ignore=shutil.ignore_patterns("__pycache__"))
    return dest
