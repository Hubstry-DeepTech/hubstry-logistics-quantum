"""Proteções de execução aplicáveis somente aos testes IQM-01."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.iqm01_netguard import activate


@pytest.fixture(autouse=True)
def iqm01_python_socket_guard(request):
    """Ativa o guarda apenas para arquivos de teste do IQM-01."""
    if "iqm01" in pathlib.Path(str(request.node.path)).name:
        activate()
