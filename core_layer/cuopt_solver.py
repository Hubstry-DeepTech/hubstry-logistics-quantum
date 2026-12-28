"""
NVIDIA cuOpt (GPU) como solver do benchmark (HLQ-GPU-POC-01).

Usa a API Python de roteamento (``cuopt.routing``) da instalacao
``cuopt-cu12`` (pip) ou do container oficial ``nvidia/cuopt``. Importacoes sao tardias: este modulo carrega em maquinas sem
GPU; so ``solve`` exige ``cudf`` e ``cuopt``.

Regras do projeto mantidas:
  * as rotas devolvidas sao BRUTAS e passam pelo verificador independente do
    runner; o custo reportado e recalculado pelo verificador sobre a matriz
    INTEIRA da instancia (nao o objetivo em float32 do cuOpt);
  * mesma regra de frota dos demais solvers: teto tecnico ``fleet_cap``;
  * cuOpt nao expoe semente na API de roteamento (verificado no codigo-fonte):
    as "sementes" do protocolo sao REPETICOES rotuladas; nao ha garantia de
    determinismo e isso e declarado em ``meta``.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Sequence

from data_layer.instance import ProblemInstance

from .baselines import _int_matrix, fleet_cap

_WARMED = False


def routes_from_route_table(rows: Sequence[Dict[str, Any]], depot: int = 0) -> List[List[int]]:
    """Converte a tabela de rotas do cuOpt (route, truck_id, location, ...) em listas de clientes.

    As linhas chegam na ordem de visita de cada veiculo; a ordem original e
    preservada (nao reordenar por ``arrival_stamp``: sem matriz de tempo todos
    os carimbos podem ser 0). O deposito (``location == depot``) e descartado.
    """
    by_truck: Dict[int, List[int]] = {}
    order: List[int] = []
    for r in rows:
        t = int(r["truck_id"])
        if t not in by_truck:
            by_truck[t] = []
            order.append(t)
        loc = int(r["location"])
        if loc != depot:
            by_truck[t].append(loc)
    return [by_truck[t] for t in order if by_truck[t]]


def _build_model(inst: ProblemInstance, cudf, routing, np):
    n = inst.n_nodes
    customers = list(inst.customers)
    fleet = fleet_cap(inst)
    dm = routing.DataModel(n, fleet, len(customers))
    dm.add_cost_matrix(cudf.DataFrame(np.asarray(_int_matrix(inst), dtype=np.float32)))
    dm.set_order_locations(cudf.Series(np.asarray(customers, dtype=np.int32)))
    dm.add_capacity_dimension(
        "demand",
        cudf.Series(np.asarray([int(inst.demands[c]) for c in customers], dtype=np.int32)),
        cudf.Series(np.full(fleet, int(inst.capacity), dtype=np.int32)),
    )
    return dm, fleet


def solve(inst: ProblemInstance, time_limit: float, seed: int = 0) -> Dict[str, Any]:
    """Resolve o CVRP com cuOpt; devolve o dicionario padrao dos baselines."""
    import numpy as np
    import cudf  # noqa: WPS433 (dependencia do container)
    from cuopt import routing  # noqa: WPS433

    global _WARMED
    meta: Dict[str, Any] = {
        "seed_note": "cuOpt nao expoe semente; 'seed' do protocolo e apenas o indice da repeticao",
        "requested_time_limit_s": time_limit,
    }
    if not _WARMED:  # a 1a chamada inclui inicializacao CUDA; fora do tempo medido
        w0 = time.perf_counter()
        wm = routing.DataModel(3, 1, 2)
        wm.add_cost_matrix(cudf.DataFrame(np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]], dtype=np.float32)))
        wm.set_order_locations(cudf.Series(np.array([1, 2], dtype=np.int32)))
        ws = routing.SolverSettings()
        ws.set_time_limit(1.0)
        routing.Solve(wm, ws)
        _WARMED = True
        meta["warmup_s_excluded_from_time"] = round(time.perf_counter() - w0, 3)

    if inst.depot != 0:
        raise ValueError("cuOpt assume o deposito no indice 0")
    t0 = time.perf_counter()
    dm, fleet = _build_model(inst, cudf, routing, np)
    settings = routing.SolverSettings()
    settings.set_time_limit(float(time_limit))
    sol = routing.Solve(dm, settings)
    status_code = int(sol.get_status())
    elapsed = time.perf_counter() - t0
    meta.update(fleet_cap=fleet, cuopt_status_code=status_code,
                cuopt_objective_float32=float(sol.get_total_objective()) if status_code == 0 else None,
                cuopt_vehicle_count=int(sol.get_vehicle_count()) if status_code == 0 else None)
    if status_code != 0:  # 0 = SUCCESS; demais: sem solucao utilizavel
        try:
            meta["cuopt_message"] = str(sol.get_error_message())
        except Exception:  # noqa: BLE001
            pass
        return {"routes": [], "time_s": elapsed, "status": "error", "meta": meta}
    table = sol.get_route()
    if hasattr(table, "to_pandas"):
        table = table.to_pandas()
    rows = table.to_dict("records")
    return {"routes": routes_from_route_table(rows, inst.depot), "time_s": elapsed, "status": "ok", "meta": meta}
