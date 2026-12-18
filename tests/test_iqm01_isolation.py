from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = "tests/test_iqm01_isolation.py"
NEW_EXECUTABLES = (
    ".github/workflows/iqm01-offline.yml",
    "core_layer/qubo_ising.py",
    "tests/conftest.py",
    "tests/fixtures_iqm01.py",
    "tests/test_iqm01_ising.py",
    "tests/test_iqm01_netguard.py",
    "tests/test_iqm01_prereg.py",
    "tests/test_iqm01_quantum.py",
    "tools/iqm01_netguard.py",
    "tools/iqm01_qaoa_offline.py",
)


def test_e6_new_executables_contain_no_remote_iqm_or_url_references():
    """A lista explícita é o conjunto de .py/.yml novos deste PR, exceto este detector."""
    forbidden = ("IQMProvider", "IQMClient", "resonance", "cocos", "http://", "https://")
    for name in NEW_EXECUTABLES:
        content = (ROOT / name).read_text(encoding="utf-8")
        assert not any(term in content for term in forbidden), name
