"""
Solvers classicos de referencia (E2-B). Todos devolvem rotas BRUTAS; quem chama
as submete ao verificador independente. Dependencias opcionais (ortools, pyvrp)
sao importadas tardiamente.

Regra de frota (protocolo): CVRPLIB nao limita a frota; solvers que exigem um
numero de veiculos recebem um TETO TECNICO ``fleet_cap(inst)`` (nao pontuado
pelo verificador).
"""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional

from data_layer.instance import ProblemInstance


def fleet_cap(inst: ProblemInstance) -> int:
    """Teto tecnico de veiculos: 1,5 x minimo por capacidade + 3 (ate n clientes)."""
    n = len(inst.customers)
    kmin = math.ceil(sum(inst.demands) / inst.capacity)
    return min(n, math.ceil(1.5 * kmin) + 3)


def _int_matrix(inst: ProblemInstance) -> List[List[int]]:
    out = []
    for row in inst.matrix:
        r = []
        for v in row:
            if float(v) != int(v):
                raise ValueError("este baseline exige custos inteiros (matriz nao inteira)")
            r.append(int(v))
        out.append(r)
    return out


def greedy_nn(inst: ProblemInstance) -> Dict[str, Any]:
    """Vizinho mais proximo com capacidade; deterministico."""
    t0 = time.perf_counter()
    left = set(inst.customers)
    routes: List[List[int]] = []
    while left:
        load, cur, route = 0.0, inst.depot, []
        while True:
            cand = [c for c in left if load + inst.demands[c] <= inst.capacity]
            if not cand:
                break
            nxt = min(cand, key=lambda c: (inst.matrix[cur][c], c))
            route.append(nxt)
            left.remove(nxt)
            load += inst.demands[nxt]
            cur = nxt
        routes.append(route)
    return {"routes": routes, "time_s": time.perf_counter() - t0, "status": "ok", "meta": {}}


def ortools_routing(inst: ProblemInstance, time_limit: float, seed: int = 0) -> Dict[str, Any]:
    """OR-Tools Routing (PATH_CHEAPEST_ARC + Guided Local Search)."""
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    t0 = time.perf_counter()
    dist = _int_matrix(inst)
    n = inst.n_nodes
    v = fleet_cap(inst)
    manager = pywrapcp.RoutingIndexManager(n, v, inst.depot)
    routing = pywrapcp.RoutingModel(manager)

    def dcb(a, b):
        return dist[manager.IndexToNode(a)][manager.IndexToNode(b)]

    cb = routing.RegisterTransitCallback(dcb)
    routing.SetArcCostEvaluatorOfAllVehicles(cb)
    dem = [int(x) for x in inst.demands]
    dcb2 = routing.RegisterUnaryTransitCallback(lambda i: dem[manager.IndexToNode(i)])
    routing.AddDimensionWithVehicleCapacity(dcb2, 0, [int(inst.capacity)] * v, True, "Cap")
    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromMilliseconds(int(time_limit * 1000))
    sol = routing.SolveWithParameters(params)
    if sol is None:
        return {"routes": [], "time_s": time.perf_counter() - t0, "status": "no_solution", "meta": {"vehicles": v}}
    routes = []
    for veh in range(v):
        idx = routing.Start(veh)
        r = []
        while not routing.IsEnd(idx):
            node = manager.IndexToNode(idx)
            if node != inst.depot:
                r.append(node)
            idx = sol.Value(routing.NextVar(idx))
        if r:
            routes.append(r)
    return {"routes": routes, "time_s": time.perf_counter() - t0, "status": "ok",
            "meta": {"vehicles": v, "objective": sol.ObjectiveValue(), "seed_note": "GLS e deterministico; seed nao usada"}}


def pyvrp_solve(inst: ProblemInstance, time_limit: float, seed: int = 0) -> Dict[str, Any]:
    """PyVRP (HGS) com o MESMO custo da instancia (matriz inteira explicita)."""
    from pyvrp import Model
    from pyvrp.stop import MaxRuntime

    t0 = time.perf_counter()
    dist = _int_matrix(inst)
    n = inst.n_nodes
    m = Model()
    locs = []
    for i in range(n):
        x, y = inst.coordinates[i] if inst.coordinates is not None else (0.0, 0.0)
        locs.append(m.add_location(x, y))
    depot = m.add_depot(locs[inst.depot])
    client_of: Dict[int, int] = {}
    for i in range(n):
        if i == inst.depot:
            continue
        m.add_client(locs[i], delivery=int(inst.demands[i]))
        client_of[len(client_of)] = i
    m.add_vehicle_type(num_available=fleet_cap(inst), capacity=int(inst.capacity),
                       start_depot=depot, end_depot=depot)
    for i in range(n):
        for j in range(n):
            if i != j:
                m.add_edge(locs[i], locs[j], distance=dist[i][j])
    res = m.solve(MaxRuntime(time_limit), seed=seed, display=False)
    routes: List[List[int]] = []
    for r in res.best.routes():
        visit = [client_of[a.idx] for a in r.schedule() if a.is_client()]
        if visit:
            routes.append(visit)
    return {"routes": routes, "time_s": time.perf_counter() - t0, "status": "ok",
            "meta": {"pyvrp_cost": int(res.cost()) if res.is_feasible() else None,
                     "pyvrp_feasible": bool(res.is_feasible())}}


def cpsat_solve(inst: ProblemInstance, time_limit: float, seed: int = 0) -> Dict[str, Any]:
    """CP-SAT (circuito multiplo + carga acumulada). Reporta status e limite."""
    from ortools.sat.python import cp_model

    t0 = time.perf_counter()
    if inst.depot != 0:
        raise ValueError("cpsat_solve exige deposito no indice 0")
    dist = _int_matrix(inst)
    n = inst.n_nodes
    cap = int(inst.capacity)
    k = fleet_cap(inst)
    m = cp_model.CpModel()
    lit = {(i, j): m.NewBoolVar(f"a{i}_{j}") for i in range(n) for j in range(n) if i != j}
    m.AddMultipleCircuit([(i, j, l) for (i, j), l in lit.items()])
    load = {i: m.NewIntVar(int(inst.demands[i]), cap, f"l{i}") for i in range(1, n)}
    for i in range(1, n):
        m.Add(load[i] == int(inst.demands[i])).OnlyEnforceIf(lit[0, i])
        for j in range(1, n):
            if i != j:
                m.Add(load[j] == load[i] + int(inst.demands[j])).OnlyEnforceIf(lit[i, j])
    m.Add(sum(lit[0, j] for j in range(1, n)) <= k)
    m.Minimize(sum(dist[i][j] * l for (i, j), l in lit.items()))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = float(time_limit)
    s.parameters.num_workers = 1
    s.parameters.random_seed = int(seed)
    status = s.Solve(m)
    name = s.StatusName(status)
    meta = {"cpsat_status": name, "vehicles_cap": k}
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"routes": [], "time_s": time.perf_counter() - t0, "status": "timeout_no_solution", "meta": meta}
    meta["objective"] = s.ObjectiveValue()
    meta["best_bound"] = s.BestObjectiveBound()
    nxt = {i: j for (i, j), l in lit.items() if s.Value(l) and i != 0}
    routes = []
    for (i, j), l in lit.items():
        if i == 0 and s.Value(l):
            r, cur = [j], j
            while nxt.get(cur, 0) != 0:
                cur = nxt[cur]
                r.append(cur)
            routes.append(r)
    return {"routes": routes, "time_s": time.perf_counter() - t0,
            "status": "optimal" if status == cp_model.OPTIMAL else "timeout_feasible", "meta": meta}
