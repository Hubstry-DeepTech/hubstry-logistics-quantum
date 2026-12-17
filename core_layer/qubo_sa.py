"""
Amostradores de simulated annealing para o QUBO do CVRP (E2-B).

Dois amostradores classicos (nenhum e quantico):
  * ``neal``     - dwave-neal ``SimulatedAnnealingSampler`` (C++, opcional);
  * ``internal`` - SA em Python puro (stdlib), deterministico por semente,
                   suficiente para os subproblemas pequenos do MVP.

Ambos devolvem amostras BRUTAS (sem reparo). Quem usa decide viabilidade com o
decodificador estrito e o verificador independente.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from .qubo_cvrp import CVRPQubo


@dataclass(frozen=True)
class Sample:
    x: Tuple[int, ...]
    energy: float


def neal_available() -> bool:
    try:
        import neal  # noqa: F401
        import dimod  # noqa: F401
    except ImportError:
        return False
    return True


def _adjacency(q: CVRPQubo) -> Tuple[List[float], List[List[Tuple[int, float]]]]:
    n = q.n_variables
    lin = [0.0] * n
    for i, c in q.linear.items():
        lin[i] = c
    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for (i, j), c in q.quadratic.items():
        adj[i].append((j, c))
        adj[j].append((i, c))
    return lin, adj


def _beta_range(lin: Sequence[float], adj) -> Tuple[float, float]:
    """Faixa de beta no estilo do neal: quente aceita ~50% da maior variacao,
    frio aceita ~1% da menor variacao nao nula."""
    biggest, smallest = 0.0, math.inf
    for i in range(len(lin)):
        total = abs(lin[i]) + sum(abs(c) for _, c in adj[i])
        biggest = max(biggest, total)
        for v in [abs(lin[i])] + [abs(c) for _, c in adj[i]]:
            if v > 0:
                smallest = min(smallest, v)
    if biggest == 0 or smallest is math.inf:
        return 0.1, 10.0
    return math.log(2.0) / biggest, math.log(100.0) / smallest


def sample_internal(
    q: CVRPQubo, *, num_reads: int, num_sweeps: int, seed: int
) -> List[Sample]:
    """SA Metropolis em Python puro com campos locais incrementais."""
    lin, adj = _adjacency(q)
    n = q.n_variables
    b0, b1 = _beta_range(lin, adj)
    ratio = (b1 / b0) ** (1.0 / max(1, num_sweeps - 1))
    rng = random.Random(seed)
    out: List[Sample] = []
    for _ in range(num_reads):
        x = [rng.getrandbits(1) for _ in range(n)]
        field = [lin[i] + sum(c * x[j] for j, c in adj[i]) for i in range(n)]
        beta = b0
        for _sweep in range(num_sweeps):
            for i in range(n):
                delta = (1 - 2 * x[i]) * field[i]
                if delta <= 0 or rng.random() < math.exp(-beta * delta):
                    s = 1 - 2 * x[i]
                    x[i] ^= 1
                    for j, c in adj[i]:
                        field[j] += s * c
            beta *= ratio
        out.append(Sample(tuple(x), q.energy(x)))
    return out


def sample_neal(
    q: CVRPQubo, *, num_reads: int, num_sweeps: int, seed: int
) -> List[Sample]:
    import neal

    qubo: Dict[Tuple[int, int], float] = {}
    for i, c in q.linear.items():
        qubo[(i, i)] = c
    for (i, j), c in q.quadratic.items():
        qubo[(i, j)] = c
    n = q.n_variables
    for i in range(n):          # garante todas as variaveis no modelo
        qubo.setdefault((i, i), 0.0)
    sampler = neal.SimulatedAnnealingSampler()
    ss = sampler.sample_qubo(qubo, num_reads=num_reads, num_sweeps=num_sweeps, seed=seed)
    out: List[Sample] = []
    for record, energy in zip(ss.samples(), ss.record.energy):
        x = tuple(int(record[i]) for i in range(n))
        out.append(Sample(x, float(energy) + q.offset))
    return out


def sample_qubo(
    q: CVRPQubo,
    *,
    sampler: str = "internal",
    num_reads: int = 20,
    num_sweeps: int = 300,
    seed: int = 0,
) -> List[Sample]:
    if sampler == "neal":
        return sample_neal(q, num_reads=num_reads, num_sweeps=num_sweeps, seed=seed)
    if sampler == "internal":
        return sample_internal(q, num_reads=num_reads, num_sweeps=num_sweeps, seed=seed)
    raise ValueError(f"amostrador desconhecido: {sampler}")
