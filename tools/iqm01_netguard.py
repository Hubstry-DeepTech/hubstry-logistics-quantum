"""Guarda de conexões Python para a execução local do IQM-01."""
from __future__ import annotations

import socket


class PythonSocketGuardError(RuntimeError):
    """Uma conexão Python foi bloqueada durante o experimento offline."""


def _blocked(*_args, **_kwargs):
    raise PythonSocketGuardError("IQM-01 bloqueia conexões por socket Python")


def activate() -> None:
    """Substitui as APIs de conexão Python antes de carregar dependências."""
    socket.socket.connect = _blocked
    socket.create_connection = _blocked
