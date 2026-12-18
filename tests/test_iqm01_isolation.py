from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = "tests/test_iqm01_isolation.py"


def _comparison_base() -> str:
    """Usa main quando disponível; checkout raso de PR usa o primeiro pai."""
    probe = subprocess.run(
        ["git", "rev-parse", "--verify", "origin/main"], cwd=ROOT, text=True, capture_output=True
    )
    if probe.returncode == 0:
        return subprocess.check_output(["git", "merge-base", "origin/main", "HEAD"], cwd=ROOT, text=True).strip()
    return subprocess.check_output(["git", "rev-parse", "HEAD^1"], cwd=ROOT, text=True).strip()


def test_e6_new_executables_contain_no_remote_iqm_or_url_references():
    names = subprocess.check_output(
        ["git", "diff", "--diff-filter=A", "--name-only", _comparison_base(), "HEAD", "--", "*.py", "*.yml"],
        cwd=ROOT, text=True,
    ).splitlines()
    forbidden = ("IQMProvider", "IQMClient", "resonance", "cocos", "http://", "https://")
    for name in names:
        if name == THIS_FILE:
            continue
        content = (ROOT / name).read_text(encoding="utf-8")
        assert not any(term in content for term in forbidden), name
