from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = "tests/test_iqm01_isolation.py"


def test_e6_new_executables_contain_no_remote_iqm_or_url_references():
    base = subprocess.check_output(["git", "merge-base", "origin/main", "HEAD"], cwd=ROOT, text=True).strip()
    names = subprocess.check_output(
        ["git", "diff", "--diff-filter=A", "--name-only", base, "HEAD", "--", "*.py", "*.yml"],
        cwd=ROOT, text=True,
    ).splitlines()
    forbidden = ("IQMProvider", "IQMClient", "resonance", "cocos", "http://", "https://")
    for name in names:
        if name == THIS_FILE:
            continue
        content = (ROOT / name).read_text(encoding="utf-8")
        assert not any(term in content for term in forbidden), name
