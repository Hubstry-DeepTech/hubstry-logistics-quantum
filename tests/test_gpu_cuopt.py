"""HLQ-GPU-POC-01: cola do cuOpt testada SEM GPU, com modulos ``cudf``/``cuopt`` falsos.

Os testes cobrem: conversao da tabela de rotas, passagem pelo verificador
independente, contrato `hlq.benchmark-results/1`, protocolos GPU e o script da GCP.
Nao provam que o cuOpt real funciona: isso so a execucao na VM mostra.
"""

import json
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core_layer import cuopt_solver  # noqa: E402
from hlq_bench import contract, runner  # noqa: E402


def test_tabela_de_rotas_descarta_deposito_e_preserva_ordem():
    rows = [
        {"route": 0, "truck_id": 1, "location": 0, "arrival_stamp": 0.0},
        {"route": 3, "truck_id": 1, "location": 3, "arrival_stamp": 0.0},
        {"route": 2, "truck_id": 1, "location": 2, "arrival_stamp": 0.0},
        {"route": 0, "truck_id": 1, "location": 0, "arrival_stamp": 0.0},
        {"route": 0, "truck_id": 0, "location": 0, "arrival_stamp": 0.0},
        {"route": 1, "truck_id": 0, "location": 1, "arrival_stamp": 0.0},
        {"route": 0, "truck_id": 0, "location": 0, "arrival_stamp": 0.0},
        {"route": 0, "truck_id": 5, "location": 0, "arrival_stamp": 0.0},
        {"route": 0, "truck_id": 5, "location": 0, "arrival_stamp": 0.0},
    ]
    assert cuopt_solver.routes_from_route_table(rows) == [[3, 2], [1]]


class _Solution:
    def __init__(self, routes, status=0):
        self._routes, self._status = routes, status

    def get_status(self):
        return self._status

    def get_total_objective(self):
        return 1.0

    def get_vehicle_count(self):
        return len(self._routes)

    def get_error_message(self):
        return "falha simulada"

    def get_route(self):
        rows = []
        for t, r in enumerate(self._routes):
            for loc in [0] + r + [0]:
                rows.append({"route": loc, "arrival_stamp": 0.0, "truck_id": t, "location": loc})
        return pd.DataFrame(rows)


class _DataModel:
    def __init__(self, n_locations, n_fleet, n_orders=-1):
        self.n, self.fleet, self.n_orders = n_locations, n_fleet, n_orders
        self.demand, self.capacity = np.zeros(n_locations), np.array([10**9])

    def add_cost_matrix(self, m):
        self.cost = m.to_numpy()

    def set_order_locations(self, s):
        self.orders = list(s.to_numpy())

    def add_capacity_dimension(self, name, demand, capacity):
        self.demand, self.capacity = demand.to_numpy(), capacity.to_numpy()


class _Settings:
    def set_time_limit(self, s):
        self.limit = s


def _install_fakes(monkeypatch, status=0):
    state = {"calls": 0}

    def solve(dm, settings):
        state["calls"] += 1
        left, routes = set(dm.orders), []
        while left:  # vizinho mais proximo respeitando capacidade
            cur, load, route = 0, 0, []
            while True:
                cand = [c for c in left if load + dm.demand[c] <= dm.capacity[0]]
                if not cand:
                    break
                nxt = min(cand, key=lambda c: (dm.cost[cur][c], c))
                route.append(int(nxt))
                left.discard(nxt)
                load += dm.demand[nxt]
                cur = nxt
            routes.append(route)
        return _Solution(routes, status)

    routing = types.SimpleNamespace(DataModel=_DataModel, SolverSettings=_Settings, Solve=solve)
    cuopt = types.ModuleType("cuopt")
    cuopt.routing = routing
    cudf = types.ModuleType("cudf")
    cudf.DataFrame, cudf.Series = pd.DataFrame, pd.Series
    monkeypatch.setitem(sys.modules, "cuopt", cuopt)
    monkeypatch.setitem(sys.modules, "cuopt.routing", routing)
    monkeypatch.setitem(sys.modules, "cudf", cudf)
    monkeypatch.setattr(cuopt_solver, "_WARMED", False)
    return state


def _protocol_b(path):
    proto = json.loads((ROOT / "benchmarks" / "protocol_gpu_cuopt_trackB.json").read_text())
    proto["seeds"] = [1, 2]
    proto["solvers"] = [s for s in proto["solvers"] if s["id"] == "cuopt_gpu_10s"]
    path.write_text(json.dumps(proto))
    return proto


def test_cuopt_falso_passa_pelo_verificador_e_pelo_contrato(monkeypatch, tmp_path):
    state = _install_fakes(monkeypatch)
    ppath = tmp_path / "p.json"
    proto = _protocol_b(ppath)
    out = runner.run_protocol(proto, ppath, tmp_path / "o.json")
    assert contract.validate(out) == []
    assert len(out["runs"]) == 2 and all(r["feasible"] for r in out["runs"])
    assert state["calls"] == 3  # 1 aquecimento + 2 repeticoes
    assert out["runs"][0]["meta"]["warmup_s_excluded_from_time"] >= 0
    assert "seed_note" in out["runs"][0]["meta"]
    assert out["instances"][0]["track"] == "B" and out["instances"][0]["best_known"] is None
    assert out["limitations"] == proto["limitations"]
    assert "cuopt-cu12" in out["run"]["versions"]


def test_status_de_falha_do_cuopt_vira_erro_registrado_e_nunca_viavel(monkeypatch, tmp_path):
    _install_fakes(monkeypatch, status=1)
    ppath = tmp_path / "p.json"
    proto = _protocol_b(ppath)
    out = runner.run_protocol(proto, ppath, tmp_path / "o.json")
    assert all((not r["feasible"]) and r["status"] == "error" for r in out["runs"])
    assert contract.validate(out) == []


def test_protocolos_gpu_espelham_instancias_e_solvers_do_e2b():
    a = json.loads((ROOT / "benchmarks" / "protocol_gpu_cuopt_trackA.json").read_text())
    e2b = json.loads((ROOT / "benchmarks" / "protocol_e2b.json").read_text())
    assert a["track"] == "A" and a["instances"] == e2b["instances"] and a["seeds"] == e2b["seeds"]
    b = json.loads((ROOT / "benchmarks" / "protocol_gpu_cuopt_trackB.json").read_text())
    e2c = json.loads((ROOT / "benchmarks" / "protocol_e2c_trackb.json").read_text())
    assert b["track"] == "B" and b["prepared_instance"] == "results/trackb_prepared_instance.json"
    assert (ROOT / b["prepared_instance"]).exists()
    assert {"pyvrp_hgs_10s"} <= {s["id"] for s in b["solvers"]}
    assert e2c["generator"]["name"]  # instancia da Trilha B existente no repo


NOTEBOOK = ROOT / "experiments" / "cuopt" / "hlq_cuopt_benchmark.ipynb"


def _nb():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def test_notebook_estrutura_instrucoes_no_topo_e_sem_saidas():
    nb = _nb()
    assert nb["nbformat"] == 4
    first = "".join(nb["cells"][0]["source"])
    assert nb["cells"][0]["cell_type"] == "markdown"
    assert "Brev" in first and "Colab" in first
    assert first.index("Brev") < first.index("Colab")  # Brev e o principal
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert c["outputs"] == [] and c["execution_count"] is None


def test_notebook_codigo_compila_e_cobre_o_fluxo():
    nb = _nb()
    code = [("".join(c["source"])) for c in nb["cells"] if c["cell_type"] == "code"]
    for i, src in enumerate(code):
        compile(src, f"celula-{i}", "exec")  # sem magics: compila como Python puro
    allsrc = "\n".join(code)
    for needle in ("git\", \"clone", "benchmark.py", "protocol_gpu_cuopt_trackA.json", "protocol_gpu_cuopt_trackB.json",
                   "contract.validate", "hlq_cuopt_results.zip", "cuopt-cu12", "nvidia-smi"):
        assert needle in allsrc, needle
    # sem credenciais embutidas
    for bad in ("BEGIN PRIVATE KEY", "AIza", "ghp_", "AKIA", "api_key", "token ="):
        assert bad not in allsrc


def test_notebook_esta_em_dia_com_o_gerador():
    sys.path.insert(0, str(ROOT / "tools"))
    import build_cuopt_notebook as b
    nb = b.build()
    for i, c in enumerate(nb["cells"]):
        c["id"] = f"hlq-{i:02d}"
    assert nb == _nb(), "rode: python tools/build_cuopt_notebook.py"


def test_nao_ha_vestigios_da_gcp():
    assert not (ROOT / "tools" / "gcp").exists()
    doc = (ROOT / "docs" / "validation" / "GPU_CUOPT_POC.md").read_text(encoding="utf-8")
    for bad in ("gcloud", "g2-standard", "NVIDIA_L4_GPUS", "Cloud Shell"):
        assert bad not in doc
