from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = "experiments/iqm/IQM-01/preregistration.json"


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def test_preregistration_has_one_immutable_creation_commit():
    created = git("log", "--diff-filter=A", "--format=%H", "--", PATH).splitlines()
    assert len(created) == 1
    history = git("log", "--format=%H", "--", PATH).splitlines()
    assert history == created
    original = subprocess.check_output(["git", "show", f"{created[0]}:{PATH}"], cwd=ROOT)
    assert (ROOT / PATH).read_bytes() == original
