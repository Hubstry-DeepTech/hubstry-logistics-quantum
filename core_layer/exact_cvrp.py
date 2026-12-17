"""
Referencia exata para instancias pequenas (S04).

Enumera TODAS as solucoes viaveis (particoes dos clientes em ate K rotas,
cada rota em todas as ordens) e devolve o conjunto de otimos. Nao usa a
formulacao QUBO. Complexidade fatorial: limitado a ``MAX_CUSTOMERS`` clientes.

Uma solucao canonica e um ``frozenset`` de rotas (tuplas): ignora a identidade
do veiculo, mas preserva a orientacao de cada rota (matrizes podem ser
assimetricas). Viabilidade vem de ``verifier.check_route`` (capacidade e
janelas); o problema de partida e CVRP ou VRPTW.

Verificacao cruzada opcional com OR-Tools CP-SAT: ``cpsat_optimal_cost``
(requer ``ortools``; deposito no indice 0 e custos inteiros).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterator, List, Optional, Tuple

from data_layer.instance import ProblemInstance

from .verifier import check_route

MAX_CUSTOMERS = 8

Solution = FrozenSet[Tuple[int, ...]]


@dataclass(frozen=True)
class ExactResult:
    optimal_cost: Optional[float]
    optimal_solutions: FrozenSet[Solution]
    all_solutions: Dict[Solution, float]

    @property
    def n_feasible(self) -> int:
        return len(self.all_solutions)


def _set_partitions(items: List[int], max_blocks: int) -> Iterator[List[List[int]]]:
    """Particoes em ate ``max_blocks`` blocos (strings de crescimento restrito)."""

    def rec(idx: int, blocks: List[List[int]]):
        if idx == len(items):
            yield [list(b) for b in blocks]
            return
        x = items[idx]
        for b in blocks:
            b.append(x)
            yield from rec(idx + 1, blocks)
            b.pop()
        if len(blocks) < max_blocks:
            blocks.append([x])
            yield from rec(idx + 1, blocks)
            blocks.pop()

    yield from rec(0, [])


def enumerate_feasible_solutions(
    inst: ProblemInstance, max_vehicles: Optional[int] = None
) -> Dict[Solution, float]:
    if inst.matrix is None:
        raise ValueError("referencia exata exige matriz de custos")
    customers = list(inst.customers)
    if len(customers) > MAX_CUSTOMERS:
        raise ValueError(
            f"referencia exata limitada a {MAX_CUSTOMERS} clientes (recebeu {len(customers)})"
        )
    k = max_vehicles if max_vehicles is not None else inst.num_vehicles
    if k is None:
        k = len(customers)

    # Rotas viaveis por subconjunto (todas as ordens viaveis).
    route_cache: Dict[Tuple[int, ...], List[Tuple[Tuple[int, ...], float]]] = {}

    def routes_for(block: Tuple[int, ...]):
        if block not in route_cache:
            opts = []
            for perm in itertools.permutations(block):
                if not check_route(inst, perm):
                    opts.append((perm, inst.route_cost(perm)))
            route_cache[block] = opts
        return route_cache[block]

    out: Dict[Solution, float] = {}
    for part in _set_partitions(customers, k):
        blocks = [tuple(sorted(b)) for b in part]
        options = [routes_for(b) for b in blocks]
        if any(not o for o in options):
            continue
        for combo in itertools.product(*options):
            sol = frozenset(r for r, _ in combo)
            out[sol] = sum(c for _, c in combo)
    return out


def solve_exact(inst: ProblemInstance, max_vehicles: Optional[int] = None) -> ExactResult:
    allsol = enumerate_feasible_solutions(inst, max_vehicles)
    if not allsol:
        return ExactResult(None, frozenset(), allsol)
    best = min(allsol.values())
    opt = frozenset(s for s, c in allsol.items() if abs(c - best) <= 1e-9)
    return ExactResult(best, opt, allsol)


def cpsat_optimal_cost(
    inst: ProblemInstance, max_vehicles: Optional[int] = None, time_limit: float = 30.0
) -> float:
    """Otimo CVRP via OR-Tools CP-SAT (verificacao cruzada da enumeracao)."""
    from ortools.sat.python import cp_model  # import tardio (dependencia opcional)

    if inst.depot != 0:
        raise ValueError("verificacao cruzada exige deposito no indice 0")
    n = inst.n_nodes
    cap = int(inst.capacity)
    k = max_vehicles if max_vehicles is not None else (inst.num_vehicles or n - 1)
    cost = inst.matrix
    if any(float(v) != int(v) for row in cost for v in row):
        raise ValueError("verificacao cruzada exige custos inteiros")

    m = cp_model.CpModel()
    lit = {}
    arcs = []
    for i in range(n):
        for j in range(n):
            if i != j:
                lit[i, j] = m.NewBoolVar(f"a{i}_{j}")
                arcs.append((i, j, lit[i, j]))
    m.AddMultipleCircuit(arcs)
    load = {i: m.NewIntVar(int(inst.demands[i]), cap, f"l{i}") for i in range(1, n)}
    for i in range(1, n):
        m.Add(load[i] == int(inst.demands[i])).OnlyEnforceIf(lit[0, i])
        for j in range(1, n):
            if i != j:
                m.Add(load[j] == load[i] + int(inst.demands[j])).OnlyEnforceIf(lit[i, j])
    m.Add(sum(lit[0, j] for j in range(1, n)) <= k)
    m.Minimize(sum(int(cost[i][j]) * lit[i, j] for (i, j) in lit))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 1
    status = solver.Solve(m)
    if status != cp_model.OPTIMAL:
        raise RuntimeError(f"CP-SAT nao provou otimalidade (status={solver.StatusName(status)})")
    return solver.ObjectiveValue()
