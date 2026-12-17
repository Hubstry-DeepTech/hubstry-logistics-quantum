"""
Pipeline decomposto (E2-B):

    decomposicao capacitada -> QUBO por posicoes em cada cluster (formulacao
    validada no S04) -> amostragem por simulated annealing CLASSICO ->
    decodificador estrito -> verificador independente -> custo.

Regras:
  * nenhuma amostra e reparada; de todas as leituras escolhe-se a de menor
    energia que o decodificador estrito E o verificador aceitam;
  * se um cluster nao produz nenhuma amostra viavel, o resultado inteiro e
    marcado INVIAVEL e o cluster e listado (sem substituicao silenciosa);
  * a verificacao final e global (cobertura, capacidade) sobre a instancia
    completa.

Sequenciadores por cluster (ablacao): ``qubo_sa`` (QUBO + SA), ``exact``
(permutacoes, ate 8 clientes) e ``nn`` (vizinho mais proximo).
"""

from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from data_layer.instance import ProblemInstance

from .decomposition import cluster_customers, subinstance
from .qubo_cvrp import CAPACITY_NONE, CAPACITY_SLACK, build_cvrp_qubo, decode_strict
from .qubo_sa import sample_qubo
from .verifier import verify_solution

SEQUENCERS = ("qubo_sa", "exact", "nn")


@dataclass
class ClusterInfo:
    customers: List[int]
    sequencer: str
    n_variables: int = 0
    n_reads: int = 0
    n_feasible_reads: int = 0
    best_energy: Optional[float] = None
    ok: bool = True
    note: str = ""


@dataclass
class PipelineResult:
    feasible: bool
    routes: List[List[int]]
    cost: Optional[float]
    violations: List[str]
    clusters: List[ClusterInfo]
    time_s: float
    config: Dict[str, Any] = field(default_factory=dict)

    @property
    def n_routes(self) -> int:
        return len(self.routes)


def _exact_order(sub: ProblemInstance, nodes: Sequence[int]) -> List[int]:
    best, best_cost = None, float("inf")
    for perm in itertools.permutations(range(1, len(nodes) + 1)):
        c = sub.route_cost(list(perm))
        if c < best_cost:
            best, best_cost = perm, c
    return list(best)


def _nn_order(sub: ProblemInstance, nodes: Sequence[int]) -> List[int]:
    left = set(range(1, len(nodes) + 1))
    cur, order = 0, []
    while left:
        nxt = min(left, key=lambda j: (sub.matrix[cur][j], j))
        order.append(nxt)
        left.remove(nxt)
        cur = nxt
    return order


def solve_decomposed(
    inst: ProblemInstance,
    *,
    cluster_method: str = "seeded_growth",
    max_cluster_size: int = 8,
    sequencer: str = "qubo_sa",
    sampler: str = "internal",
    num_reads: int = 20,
    num_sweeps: int = 300,
    seed: int = 0,
    capacity_in_qubo: bool = True,
) -> PipelineResult:
    if sequencer not in SEQUENCERS:
        raise ValueError(f"sequenciador desconhecido: {sequencer}")
    t0 = time.perf_counter()
    clusters = cluster_customers(inst, cluster_method, max_size=max_cluster_size, seed=seed)
    infos: List[ClusterInfo] = []
    routes: List[List[int]] = []
    problems: List[str] = []

    for k, cl in enumerate(clusters):
        sub = subinstance(inst, cl)
        info = ClusterInfo(customers=list(cl), sequencer=sequencer)
        local: Optional[List[int]] = None
        if sequencer == "exact":
            local = _exact_order(sub, cl)
        elif sequencer == "nn":
            local = _nn_order(sub, cl)
        else:
            q = build_cvrp_qubo(sub, capacity_mode=CAPACITY_SLACK if capacity_in_qubo else CAPACITY_NONE)
            info.n_variables = q.n_variables
            samples = sample_qubo(
                q, sampler=sampler, num_reads=num_reads, num_sweeps=num_sweeps,
                seed=seed * 100003 + k,
            )
            info.n_reads = len(samples)
            for s in sorted(samples, key=lambda s: s.energy):
                dec = decode_strict(q, s.x)
                if dec.routes is None:
                    continue
                if not verify_solution(sub, dec.routes, max_vehicles=1).ok:
                    continue
                info.n_feasible_reads += 1
                if local is None:
                    local = list(dec.routes[0])
                    info.best_energy = s.energy
            if local is None:
                info.ok = False
                info.note = "nenhuma amostra viavel (decodificador estrito + verificador)"
        if local is None:
            problems.append(f"cluster {k} {cl}: {info.note}")
        else:
            routes.append([cl[i - 1] for i in local])
        infos.append(info)

    feasible = not problems
    violations = list(problems)
    cost: Optional[float] = None
    if feasible:
        ver = verify_solution(inst, routes)
        feasible = ver.ok
        violations = [f"{v.code}: {v.message}" for v in ver.violations]
        cost = ver.cost if ver.ok else None
    return PipelineResult(
        feasible=feasible,
        routes=routes,
        cost=cost,
        violations=violations,
        clusters=infos,
        time_s=time.perf_counter() - t0,
        config=dict(
            cluster_method=cluster_method, max_cluster_size=max_cluster_size,
            sequencer=sequencer, sampler=sampler if sequencer == "qubo_sa" else None,
            num_reads=num_reads if sequencer == "qubo_sa" else None,
            num_sweeps=num_sweeps if sequencer == "qubo_sa" else None, seed=seed,
            capacity_in_qubo=capacity_in_qubo if sequencer == "qubo_sa" else None,
        ),
    )
