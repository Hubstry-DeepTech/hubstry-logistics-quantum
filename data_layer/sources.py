"""
Registro das fontes publicas previstas (Trilhas A e B).

Este modulo NAO baixa nada. Ele documenta origem, licenca e natureza; o SHA-256
esperado de cada arquivo so e preenchido por quem o obteve e conferiu
(``download_verified`` recusa download sem hash). Hashes nao medidos ficam
``None`` e jamais sao inventados.

Decisoes registradas (Etapa 1):
  * CVRPLIB: o site nao declara licenca explicita verificavel; uso limitado a
    pesquisa, sem redistribuir instancias no repositorio (cache ignorado).
    Instancias X sao geradas por gerador publicado -> natureza "sintetica".
  * LoggiBUD: MIT; segundo o proprio README, os dados sao sintetizados a partir
    de fontes publicas -> natureza "derivada" (nao "real").
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .instance import Nature


@dataclass(frozen=True)
class DatasetSource:
    name: str
    homepage: str
    url_template: str
    license: str
    nature: Nature
    note: str
    expected_sha256: Optional[str] = None   # preencher somente apos medir


CVRPLIB_X = DatasetSource(
    name="CVRPLIB (conjunto X, Uchoa et al.)",
    homepage="http://vrp.atd-lab.inf.puc-rio.br/",
    url_template="http://vrp.atd-lab.inf.puc-rio.br/media/com_vrp/instances/X/{name}.vrp",
    license="nao declarada explicitamente no site (pesquisa; nao redistribuir)",
    nature=Nature.SYNTHETIC,
    note="BKS publicada no mesmo site; BKS nao e otimo comprovado.",
)

CVRPLIB_SOLOMON = DatasetSource(
    name="CVRPLIB (Solomon, VRPTW)",
    homepage="http://vrp.atd-lab.inf.puc-rio.br/",
    url_template="http://vrp.atd-lab.inf.puc-rio.br/media/com_vrp/instances/Solomon/{name}.txt",
    license="nao declarada explicitamente no site (pesquisa; nao redistribuir)",
    nature=Nature.SYNTHETIC,
    note="VRPTW: janelas e tempos de servico preservados; convencao do BKS deve ser declarada.",
)

LOGGIBUD = DatasetSource(
    name="LoggiBUD (Loggi Benchmark for Urban Deliveries)",
    homepage="https://github.com/loggi/loggibud",
    url_template="(ver README do LoggiBUD; arquivo de instancias CVRP em JSON)",
    license="MIT",
    nature=Nature.DERIVED,
    note=(
        "Dados sintetizados a partir de fontes publicas (declarado pelo projeto). "
        "Inclui o Rio de Janeiro. Sem matriz: usar OSRM (S03)."
    ),
)

SOURCES = {
    "cvrplib_x": CVRPLIB_X,
    "cvrplib_solomon": CVRPLIB_SOLOMON,
    "loggibud": LOGGIBUD,
}
