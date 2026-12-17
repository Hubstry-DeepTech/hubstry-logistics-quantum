"""
Decomposicao capacitada (E2-B): agrupa clientes em clusters que respeitam a
capacidade do veiculo e um tamanho maximo (limite do QUBO por cluster).

Cada cluster vira UMA rota (um veiculo); a ordem de visita dentro do cluster e
decidida depois (QUBO + SA, exato ou vizinho mais proximo). Metodos:

  seeded_growth  (padrao) semeia no cliente nao atribuido mais distante do
                 deposito e agrega o cliente mais proximo (distancia da matriz
                 a qualquer membro) enquanto couber. Usa so a matriz, portanto
                 vale para a Trilha A (matriz original) e para a B (OSRM).
  sweep          varre clientes por angulo em torno do deposito (Gillett-Miller);
                 exige coordenadas; a semente rotaciona o ponto de partida.
  random         ordem aleatoria (semente) preenchendo clusters em sequencia;
                 controle negativo da ablacao.

Garantias (testadas): particao exata dos clientes, carga <= capacidade e
tamanho <= max_size. Nenhum cliente e descartado ou duplicado.
"""

from __future__ import annotations

import math
import random
from typing import List, Sequence

from data_layer.instance import InstanceError, ProblemInstance, ProblemType

METHODS = ("seeded_growth", "sweep", "random")


def _fits(load: float, size: int, demand: float, capacity: float, max_size: int) -> bool:
    return size < max_size and load + demand <= capacity


def _sequential_fill(order: Sequence[int], inst: ProblemInstance, max_size: int) -> List[List[int]]:
    clusters: List[List[int]] = []
    cur: List[int] = []
    load = 0.0
    for c in order:
        d = inst.demands[c]
        if cur and not _fits(load, len(cur), d, inst.capacity, max_size):
            clusters.append(cur)
            cur, load = [], 0.0
        cur.append(c)
        load += d
    if cur:
        clusters.append(cur)
    return clusters


def cluster_customers(
    inst: ProblemInstance, method: str = "seeded_growth", *, max_size: int = 8, seed: int = 0
) -> List[List[int]]:
    if inst.problem_type is not ProblemType.CVRP:
        raise InstanceError("decomposicao implementada somente para CVRP")
    if inst.matrix is None:
        raise InstanceError("decomposicao exige matriz de custos")
    if max_size < 1:
        raise ValueError("max_size deve ser >= 1")
    if method not in METHODS:
        raise ValueError(f"metodo de agrupamento desconhecido: {method}")
    d = inst.matrix
    depot = inst.depot
    customers = list(inst.customers)

    if method == "random":
        order = customers[:]
        random.Random(seed).shuffle(order)
        return _sequential_fill(order, inst, max_size)

    if method == "sweep":
        if inst.coordinates is None or inst.coordinate_system != "euclidean":
            raise InstanceError("sweep exige coordenadas euclidianas")
        cx, cy = inst.coordinates[depot]
        ang = {c: math.atan2(inst.coordinates[c][1] - cy, inst.coordinates[c][0] - cx) for c in customers}
        order = sorted(customers, key=lambda c: (ang[c], c))
        shift = random.Random(seed).randrange(len(order)) if seed else 0
        return _sequential_fill(order[shift:] + order[:shift], inst, max_size)

    # seeded_growth
    unassigned = set(customers)
    clusters: List[List[int]] = []
    while unassigned:
        s = max(unassigned, key=lambda c: (d[depot][c], -c))
        cluster = [s]
        unassigned.remove(s)
        load = inst.demands[s]
        while True:
            best, best_dist = None, math.inf
            for c in unassigned:
                if not _fits(load, len(cluster), inst.demands[c], inst.capacity, max_size):
                    continue
                dist = min(d[m][c] for m in cluster)
                if (dist, c) < (best_dist, best if best is not None else math.inf):
                    best, best_dist = c, dist
            if best is None:
                break
            cluster.append(best)
            unassigned.remove(best)
            load += inst.demands[best]
        clusters.append(cluster)
    return clusters


def subinstance(inst: ProblemInstance, cluster: Sequence[int]) -> ProblemInstance:
    """Sub-instancia CVRP com deposito + cluster e 1 veiculo (sem BKS)."""
    nodes = [inst.depot] + list(cluster)
    matrix = tuple(tuple(inst.matrix[a][b] for b in nodes) for a in nodes)
    coords = None
    if inst.coordinates is not None:
        coords = tuple(inst.coordinates[a] for a in nodes)
    return ProblemInstance(
        instance_id=f"{inst.instance_id}#cluster{'-'.join(map(str, cluster))}",
        problem_type=ProblemType.CVRP,
        depot=0,
        demands=tuple(inst.demands[a] for a in nodes),
        capacity=inst.capacity,
        num_vehicles=1,
        coordinates=coords,
        coordinate_system=inst.coordinate_system if coords is not None else None,
        matrix=matrix,
        cost_convention=inst.cost_convention,
        provenance=inst.provenance.with_transformation(
            f"subinstance(cluster={list(cluster)}): deposito + cluster, 1 veiculo"
        ),
    )
