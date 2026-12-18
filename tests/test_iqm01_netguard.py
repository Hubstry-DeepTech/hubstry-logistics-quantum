from __future__ import annotations

import socket

import pytest

from tools.iqm01_netguard import PythonSocketGuardError


def test_e7_python_socket_guard_blocks_connection():
    with pytest.raises(PythonSocketGuardError):
        socket.create_connection(("127.0.0.1", 9), timeout=0.01)
