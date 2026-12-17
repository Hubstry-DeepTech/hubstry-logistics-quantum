"""Metadados E2-A fixados após a primeira aquisição Actions."""

from data_layer.sources import OFFICIAL_CVRPLIB_ASSETS, PYVRP_VRPLIB_COMMIT


def test_assets_cvrplib_tem_hash_url_imutavel_e_metadados():
    assert [a.key for a in OFFICIAL_CVRPLIB_ASSETS] == [
        "A-n32-k5.vrp", "A-n32-k5.sol", "P-n16-k8.vrp", "P-n16-k8.sol", "X-n101-k25.vrp", "X-n101-k25.sol"
    ]
    for asset in OFFICIAL_CVRPLIB_ASSETS:
        assert len(asset.sha256) == 64 and all(c in "0123456789abcdef" for c in asset.sha256)
        assert f"/{PYVRP_VRPLIB_COMMIT}/" in asset.url
        assert asset.license == "MIT" and asset.retrieved_at == "2026-12-17"


def test_bks_e_diferente_de_otimo_provado_nos_metadados():
    sols = [a for a in OFFICIAL_CVRPLIB_ASSETS if a.key.endswith(".sol")]
    assert sols and all("BKS" in a.note and "proven" not in a.note.lower() for a in sols)
