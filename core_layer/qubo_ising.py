"""Conversão exata de QUBO para Ising usada pelo IQM-01.

Convenção: ``x_i = (1 - z_i) / 2``; portanto ``z_i=+1`` representa o bit
``x_i=0``.  ``qubo_to_ising`` devolve coeficientes *não normalizados* para
preservar a energia e permitir E1.  O experimento normaliza apenas ``h`` e
``J`` antes de construir a camada de custo QAOA.
"""
from __future__ import annotations

from typing import Dict, Mapping, Sequence, Tuple

from .qubo_cvrp import CVRPQubo


def qubo_to_ising(q: CVRPQubo) -> tuple[Dict[int, float], Dict[Tuple[int, int], float], float, list[int]]:
    """Converte ``q`` sem alterar a escala nem descartar variáveis isoladas."""
    h = {i: -0.5 * q.linear.get(i, 0.0) for i in range(q.n_variables)}
    j: Dict[Tuple[int, int], float] = {}
    const = float(q.offset) + 0.5 * sum(q.linear.values())
    for (i, k), coefficient in q.quadratic.items():
        if i >= k:
            raise ValueError("pares QUBO devem respeitar i < j")
        const += 0.25 * coefficient
        h[i] -= 0.25 * coefficient
        h[k] -= 0.25 * coefficient
        if coefficient:
            j[i, k] = 0.25 * coefficient
    return h, j, const, list(range(q.n_variables))


def ising_energy(
    h: Mapping[int, float],
    j: Mapping[Tuple[int, int], float],
    const: float,
    z: Sequence[int],
) -> float:
    """Avalia ``const + Σ h_i z_i + Σ J_ij z_i z_j``."""
    return float(const + sum(value * z[i] for i, value in h.items()) + sum(
        value * z[i] * z[k] for (i, k), value in j.items()
    ))
