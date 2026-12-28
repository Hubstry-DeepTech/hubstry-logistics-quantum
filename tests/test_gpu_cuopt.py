"""HLQ-GPU-POC-01: cola do cuOpt testada SEM GPU, com modulos ``cudf``/``cuopt`` falsos.

Os testes cobrem: conversao da tabela de rotas, passagem pelo verificador
independente, contrato `hlq.benchmark-results/1` e protocolos GPU.
Nao provam que o cuOpt real funciona: isso so a execucao em GPU mostra.
"""

import dataclasses
import json
import sys
import types
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core_layer import cuopt_solver  # noqa: E402
from hlq_bench import contract, runner  # noqa: E402
from s04_fixtures import F1  # noqa: E402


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
        # Mesma checagem do cuOpt 26.10.1: uma demanda por pedido e uma capacidade por veiculo.
        if len(demand) != (self.n if self.n_orders == -1 else self.n_orders):
            raise ValueError("demand size doesn't match number of orders")
        if len(capacity) != self.fleet:
            raise ValueError("capacity size doesn't match number of vehicles")
        self.demand, self.capacity = dict(zip(self.orders, demand.to_numpy())), capacity.to_numpy()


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


@pytest.mark.parametrize("depot, demands, orders, expected", [
    (0, (0, 2, 3, 4), [1, 2, 3], [2, 3, 4]),
    (2, (5, 2, 0, 3), [0, 1, 3], [5, 2, 3]),
])
def test_demandas_seguem_os_pedidos_sem_o_deposito(depot, demands, orders, expected):
    """Quantidade, ordem e valores: o cuOpt exige uma demanda por pedido, na ordem dos pedidos."""
    inst = dataclasses.replace(F1, depot=depot, demands=demands)
    sent = {}

    class Model(_DataModel):
        def add_capacity_dimension(self, name, demand, capacity):
            super().add_capacity_dimension(name, demand, capacity)
            sent["demand"] = demand

    cudf = types.SimpleNamespace(DataFrame=pd.DataFrame, Series=pd.Series)
    dm, _ = cuopt_solver._build_model(inst, cudf, types.SimpleNamespace(DataModel=Model), np)
    assert dm.n_orders == len(sent["demand"]) == 3
    assert [int(x) for x in dm.orders] == orders
    assert sent["demand"].tolist() == expected
    assert sent["demand"].dtype == np.int32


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
