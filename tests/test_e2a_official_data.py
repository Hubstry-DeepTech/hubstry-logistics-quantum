"""Integração E2-A: executa somente quando o workflow fornece manifesto oficial.

Os dados oficiais ficam em ``data/cache/official-e2a`` (gitignored) e o caminho
para o manifesto vem de ``E2A_OFFICIAL_MANIFEST``. Em CI rápida/local, pula.
"""

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from data_layer.cvrplib import read_cvrplib, read_cvrplib_best_known
from data_layer.download import sha256_file
from data_layer.instance import Nature, Provenance

MANIFEST = os.environ.get("E2A_OFFICIAL_MANIFEST")
if not MANIFEST:
    pytest.skip("E2A_OFFICIAL_MANIFEST nao definido: aquisicao oficial so no workflow E2-A", allow_module_level=True)

root = Path(__file__).resolve().parents[1]
data = json.loads(Path(MANIFEST).read_text(encoding="utf-8"))


def _prov(item):
    return Provenance(
        source_name="CVRPLIB",
        url=item["url"],
        version="first-acquisition-pending-freeze",
        license="nao declarada explicitamente no site (pesquisa; nao redistribuir)",
        sha256=item["sha256"],
        nature=Nature.SYNTHETIC,
        retrieved_at=data["executed_at"][:10],
    )


@pytest.mark.parametrize("name", ["A-n32-k5", "P-n16-k8", "X-n101-k25"])
def test_cvrplib_oficial_hash_e_leitura(name):
    vrp = data["cvrplib"]["assets"][f"{name}.vrp"]
    sol = data["cvrplib"]["assets"][f"{name}.sol"]
    assert vrp["status"] == sol["status"] == "verified_fixed_hash"
    path = root / vrp["path"]
    assert path.exists() and sha256_file(path) == vrp["sha256"]
    inst = read_cvrplib(path, _prov(vrp))
    assert inst.instance_id == name and inst.matrix is not None
    assert inst.cost_convention.matrix_origin.value == "original"
    bks_path = root / sol["path"]
    assert sha256_file(bks_path) == sol["sha256"]
    bks = read_cvrplib_best_known(bks_path, source=sol["url"])
    assert bks.kind.value == "BKS" and bks.cost >= 0


def test_loggibud_resulto_registrado_sem_exigir_sucesso():
    # A Trilha A permanece válida mesmo se o repositório/dado RJ estiver inacessível.
    assert data["loggibud"]["status"] in {
        "sample_acquired", "sample_incompatible", "no_small_rj_json", "failed", "discovered"
    }
