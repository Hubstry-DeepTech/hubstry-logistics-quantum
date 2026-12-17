"""E2-C: Trilha B (instancia derivada + OSRM) testada com um OSRM FALSO local."""

import copy
import json
import math
import os
import re
import sys
import threading
import http.server
import urllib.parse

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from data_layer.instance import IncomparableBKSError, MatrixOrigin, Nature  # noqa: E402
from hlq_bench import contract, runner, trackb  # noqa: E402

CFG = {"name": "teste-rj", "region_label": "rj", "seed": 7, "n_deliveries": 12, "size_min": 1, "size_max": 10,
       "capacity": 28, "sample_bbox": [-43.26, -22.98, -43.15, -22.89], "depot_hint": [-43.1743, -22.9028],
       "osrm_image": "osrm/osrm-backend:v5.25.0", "osrm_algorithm": "mld"}
OSM = {"url": "https://download.geofabrik.de/south-america/brazil/sudeste/sudeste-261216.osm.pbf",
       "version": "sudeste-261216.osm.pbf", "pbf_sha256": "a" * 64, "extract_sha256": "b" * 64,
       "extract_bbox": [-43.30, -23.02, -43.10, -22.85], "retrieved_at": "2026-12-17"}


def _km(a, b):
    return math.hypot((a[0] - b[0]) * 102.0, (a[1] - b[1]) * 111.0)


class FakeOSRM(http.server.BaseHTTPRequestHandler):
    """/nearest devolve o proprio ponto; /table devolve distancias euclidianas (m) assimetricas."""

    def do_GET(self):  # noqa: N802
        parts = self.path.split("?")[0].split("/")  # urlparse separaria ";" como params
        coords = [tuple(map(float, c.split(","))) for c in parts[4].split(";")]
        if parts[1] == "nearest":
            body = {"code": "Ok", "waypoints": [{"location": list(coords[0]), "distance": 12.3, "name": "x"}]}
        else:
            d = [[round(_km(a, b) * 1000 * (1.0 + (0.03 if i > j else 0.0))) for j, b in enumerate(coords)]
                 for i, a in enumerate(coords)]
            body = {"code": "Ok", "distances": d, "durations": [[v / 8.0 for v in r] for r in d]}
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


@pytest.fixture()
def osrm_local():
    srv = http.server.HTTPServer(("127.0.0.1", 0), FakeOSRM)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    srv.server_close()


def test_recusa_servidor_osrm_publico():
    with pytest.raises(ValueError, match="local"):
        trackb.build_prepared(trackb.http_get_json, "https://router.project-osrm.org", CFG, OSM)


def test_prepara_instancia_derivada_reprodutivel_e_rotulada(osrm_local):
    a = trackb.build_prepared(trackb.http_get_json, osrm_local, CFG, OSM)
    b = trackb.build_prepared(trackb.http_get_json, osrm_local, CFG, OSM)
    assert a["content_sha256"] == b["content_sha256"]                    # semente fixa => igual
    assert len(a["deliveries"]) == 12 and "NAO e LoggiBUD" in a["not_loggibud"]
    assert all(1 <= d["size"] <= 10 for d in a["deliveries"])
    assert len(a["matrix_distance_m"]) == 13 and all(isinstance(v, int) for r in a["matrix_distance_m"] for v in r)
    other = trackb.build_prepared(trackb.http_get_json, osrm_local, {**CFG, "seed": 8}, OSM)
    assert other["content_sha256"] != a["content_sha256"]


def test_instancia_trilha_b_usa_matriz_osrm_sem_bks_e_com_proveniencia(osrm_local):
    doc = trackb.build_prepared(trackb.http_get_json, osrm_local, CFG, OSM)
    inst = trackb.instance_from_prepared(doc)
    assert inst.cost_convention.matrix_origin is MatrixOrigin.OSRM
    assert inst.best_known is None
    with pytest.raises(IncomparableBKSError):
        inst.gap_vs_bks(100)
    assert inst.provenance.nature is Nature.DERIVED and "ODbL" in inst.provenance.license
    assert any("NAO e LoggiBUD" in t for t in inst.provenance.transformations)
    assert any("with_matrix(osrm)" in t for t in inst.provenance.transformations)
    bad = copy.deepcopy(doc)
    bad["matrix_distance_m"][1][2] += 1
    with pytest.raises(ValueError, match="content_sha256"):
        trackb.instance_from_prepared(bad)


def test_runner_trilha_b_referencia_experimental_gaps_e_emissoes_estimadas(osrm_local, tmp_path):
    doc = trackb.build_prepared(trackb.http_get_json, osrm_local, CFG, OSM)
    prep = tmp_path / "prep.json"
    prep.write_text(json.dumps(doc))
    protocol = {
        "protocol_id": "teste-b", "track": "B", "prepared_instance": str(prep), "emissions_profile": "van_diesel",
        "seeds": [1], "solvers": [
            {"id": "greedy_nn", "group": "baseline", "kind": "greedy_nn", "seeds": "single"},
            {"id": "exact_seq_s4", "group": "qubo_experimental", "kind": "decomposed", "cluster_method": "seeded_growth",
             "max_cluster_size": 4, "sequencer": "exact", "seeds": "single"}]}
    loader = trackb.load_prepared  # prepared_instance absoluto: Path(root)/abs == abs
    ppath = tmp_path / "p.json"
    ppath.write_text(json.dumps(protocol))
    out = runner.run_protocol(protocol, ppath, tmp_path / "o.json", loader=loader)
    assert contract.validate(out) == []
    inst = out["instances"][0]
    assert inst["track"] == "B" and inst["best_known"] is None
    ref = inst["reference"]
    assert ref["kind"] == "best_experimental" and ref["cost"] == min(r["cost"] for r in out["runs"] if r["feasible"])
    for r in out["runs"]:
        assert r["gap_vs_bks_pct"] is None
        if r["feasible"]:
            assert r["gap_vs_reference_pct"] >= 0
            est = r["meta"]["emissions_estimate"]
            assert est["kind"].startswith("ESTIMADO") and est["distance_km"] == pytest.approx(r["cost"] / 1000.0)
            assert est["co2_fossil_kg_estimated"]["low"] < est["co2_fossil_kg_estimated"]["central"] < est["co2_fossil_kg_estimated"]["high"]
    assert out["emission_model"]["kind"].startswith("ESTIMADO") and out["emission_model"]["limitations"]
    assert any("NAO e LoggiBUD" in s for s in out["limitations"])


def test_contrato_nao_mistura_trilhas_nem_aceita_bks_na_trilha_b():
    base = {"instance_id": "x", "n_customers": 3, "capacity": 5, "rounding": "nint",
            "source": {"url": "u", "sha256": "a" * 64, "license": "l", "nature": "derivada", "version": "v"}}
    a = {**base, "track": "A", "matrix_origin": "original", "best_known": {"cost": 1, "kind": "BKS", "source": "s"}}
    b_bad = {**base, "instance_id": "y", "track": "B", "matrix_origin": "osrm",
             "best_known": {"cost": 1, "kind": "BKS", "source": "s"}, "reference": {"kind": "best_experimental"}}
    doc = {"schema": contract.SCHEMA, "run": {k: 1 for k in ("run_id", "created_at", "command", "git_commit", "protocol_id",
           "protocol_sha256", "environment", "versions")}, "protocol": {}, "instances": [a, b_bad], "runs": [],
           "aggregates": [], "limitations": []}
    errs = " ".join(contract.validate(doc))
    assert "nao se misturam" in errs and "Trilha B nao tem BKS" in errs


def test_resultados_versionados_de_ambas_as_trilhas_validam_no_contrato():
    from hlq_bench import dashboard_view as dv
    names = {p.name for p in dv.available_results()}
    assert {"benchmark_results.json", "trackb_results.json"} <= names
    doc, errs = dv.load_results(dv.RESULTS_DIR / "trackb_results.json")
    assert errs == [] and dv.track_of(doc) == "B"
    assert dv.emission_rows(doc, doc["instances"][0]["instance_id"])
