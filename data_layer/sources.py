"""Registro de fontes públicas e artefatos fixados (Trilhas A e B).

Apenas metadados/hashes entram no Git; os dados ficam em ``data/cache/``
(ignorado). Hashes E2-A foram medidos no primeiro download realizado pelo
GitHub Actions run 50093404334 em 2026-12-17 e ficaram fixados abaixo. A
origem dos bytes é explicitamente o espelho MIT PyVRP/VRPLIB em commit fixo,
que contém instâncias CVRPLIB; não se afirma download direto do catálogo
CVRPLIB, pois os caminhos antigos do catálogo retornaram 404 no run 50092845657.

LoggiBUD: o README do projeto declara licença MIT e dados sintetizados de fontes
públicas (natureza derivada). A descoberta Actions não encontrou JSON RJ <=30MiB
no commit registrado; sem amostra oficial não há hash inventado.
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
    expected_sha256: Optional[str] = None


@dataclass(frozen=True)
class OfficialAsset:
    """Artefato público com URL imutável e SHA-256 fixado."""

    key: str
    source_name: str
    url: str
    version: str
    license: str
    nature: Nature
    sha256: str
    retrieved_at: str
    note: str


PYVRP_VRPLIB_COMMIT = "309f18900f54a91ec3aeaf8b840c0db351aa8c5d"
_PYVRP_RAW = f"https://raw.githubusercontent.com/PyVRP/VRPLIB/{PYVRP_VRPLIB_COMMIT}/tests/data/cvrplib"

# Subconjunto CVRPLIB pequeno/fixo para Trilha A. A-n32, P-n16 e a menor X
# disponível no espelho. E-n22-k4 é ausente neste espelho, registrado em docs.
OFFICIAL_CVRPLIB_ASSETS = (
    OfficialAsset("A-n32-k5.vrp", "PyVRP/VRPLIB mirror of CVRPLIB", f"{_PYVRP_RAW}/A-n32-k5.vrp", PYVRP_VRPLIB_COMMIT, "MIT", Nature.SYNTHETIC, "2ebedd0631c4c56c08ba3b1476ac874a7d54cc448bd3795de534f43b2c099ce2", "2026-12-17", "CVRPLIB instance; original catalog direct paths returned 404."),
    OfficialAsset("A-n32-k5.sol", "PyVRP/VRPLIB mirror of CVRPLIB", f"{_PYVRP_RAW}/A-n32-k5.sol", PYVRP_VRPLIB_COMMIT, "MIT", Nature.DERIVED, "a23da588e19d97533c94fb574ed42edfade007465d7448e4840885b0888404ca", "2026-12-17", "BKS file; not an optimum proof."),
    OfficialAsset("P-n16-k8.vrp", "PyVRP/VRPLIB mirror of CVRPLIB", f"{_PYVRP_RAW}/P-n16-k8.vrp", PYVRP_VRPLIB_COMMIT, "MIT", Nature.SYNTHETIC, "122bf4349112f700d351def4ffee143f146346f2ec6e5618af07513d5cf8be7b", "2026-12-17", "CVRPLIB instance; original catalog direct paths returned 404."),
    OfficialAsset("P-n16-k8.sol", "PyVRP/VRPLIB mirror of CVRPLIB", f"{_PYVRP_RAW}/P-n16-k8.sol", PYVRP_VRPLIB_COMMIT, "MIT", Nature.DERIVED, "e80109e94ee65cf026a0fb8f7431ac3945974f961e6ff8b573e7fba5b8396cce", "2026-12-17", "BKS file; not an optimum proof."),
    OfficialAsset("X-n101-k25.vrp", "PyVRP/VRPLIB mirror of CVRPLIB", f"{_PYVRP_RAW}/X-n101-k25.vrp", PYVRP_VRPLIB_COMMIT, "MIT", Nature.SYNTHETIC, "38ba943084fc5ef2e7e681bfad2c926ec93c5870dbe2d180cc02b08f748113cb", "2026-12-17", "Smallest X instance available in this mirror."),
    OfficialAsset("X-n101-k25.sol", "PyVRP/VRPLIB mirror of CVRPLIB", f"{_PYVRP_RAW}/X-n101-k25.sol", PYVRP_VRPLIB_COMMIT, "MIT", Nature.DERIVED, "fe64a62947aa1c8379bb5a119ccdb774bb963ec50d13e5e00bee878d067e4f1c", "2026-12-17", "BKS file; not an optimum proof."),
)
OFFICIAL_CVRPLIB_BY_KEY = {asset.key: asset for asset in OFFICIAL_CVRPLIB_ASSETS}

CVRPLIB_X = DatasetSource(
    name="CVRPLIB (conjunto X, Uchoa et al.)",
    homepage="https://galgos.inf.puc-rio.br/cvrplib/",
    url_template="espelho MIT PyVRP/VRPLIB no commit fixado; ver OFFICIAL_CVRPLIB_ASSETS",
    license="MIT para o espelho; uso dos bytes CVRPLIB limitado a pesquisa",
    nature=Nature.SYNTHETIC,
    note="BKS publicada em .sol e separada de ótimo comprovado.",
)

CVRPLIB_SOLOMON = DatasetSource(
    name="CVRPLIB (Solomon, VRPTW)",
    homepage="https://galgos.inf.puc-rio.br/cvrplib/",
    url_template="nenhum artefato Solomon oficial fixado nesta etapa",
    license="nao declarada explicitamente no catalogo original (pesquisa; nao redistribuir)",
    nature=Nature.SYNTHETIC,
    note="VRPTW: janelas e tempos de serviço preservados; sem BKS oficial fixada em E2-A.",
)

LOGGIBUD = DatasetSource(
    name="LoggiBUD (Loggi Benchmark for Urban Deliveries) - INACESSIVEL em 2026-12-17",
    homepage="https://github.com/loggi/loggibud (inexistente para a API do GitHub)",
    url_template="nenhum arquivo adquirido: ver nota",
    license="NAO VERIFICADA: sem arquivo LICENSE em nenhuma copia encontrada; o README da copia thnery/loggibud declara MIT",
    nature=Nature.DERIVED,
    note=(
        "Evidencia (Actions 50115088605, tools/e2c_discover.py): (1) loggi/loggibud -> HTTP 404 na API e ausente da "
        "lista de repositorios da organizacao loggi; (2) a unica copia encontrada, thnery/loggibud (commit "
        "cda04c23750e20d9eae781e53753e345fae9b6d2, nao marcada como fork pela API), nao contem dados nem LICENSE; "
        "(3) o link do dataset citado em docs/quickstart.md (https://loggibud.s3.amazonaws.com/dataset.zip) "
        "retorna HTTP 404. Sem dados do Rio acessiveis, nenhum SHA-256 do LoggiBUD existe. A Trilha B usa instancia "
        "derivada do OpenStreetMap (OSM_RIO_SOURCE) e NAO e LoggiBUD."
    ),
)

@dataclass(frozen=True)
class OsmExtractSource:
    """Extrato do OpenStreetMap (ODbL) usado para o OSRM; hash fixado apos a 1a obtencao."""

    name: str
    url: str                       # URL datada (conteudo imutavel enquanto o Geofabrik a mantiver)
    version: str
    license: str
    homepage: str
    expected_sha256: Optional[str]  # None = bootstrap; fixado apos medicao no Actions (run 50119074546)
    retrieved_at: str
    note: str


OSM_RIO_SOURCE = OsmExtractSource(
    name="OpenStreetMap - Geofabrik, Brasil/Sudeste",
    url="https://download.geofabrik.de/south-america/brazil/sudeste/sudeste-261216.osm.pbf",
    version="sudeste-261216.osm.pbf",
    license="ODbL 1.0 (c) OpenStreetMap contributors",
    homepage="https://download.geofabrik.de/south-america/brazil/sudeste.html",
    expected_sha256="64ef8e087cf26e3ff459867ee5e84fd661ac51eb4ad3189ef5b1f381030037cc",
    retrieved_at="2026-12-17",
    note="Arquivo datado; o Geofabrik nao garante retencao longa de arquivos datados (limite de reprodutibilidade).",
)

SOURCES = {"cvrplib_x": CVRPLIB_X, "cvrplib_solomon": CVRPLIB_SOLOMON, "loggibud": LOGGIBUD}
