from __future__ import annotations

import itertools

import pytest

from core_layer.exact_cvrp import solve_exact
from core_layer.qubo_cvrp import CAPACITY_NONE, build_cvrp_qubo, decode_strict
from core_layer.qubo_ising import ising_energy, qubo_to_ising
from core_layer.verifier import verify_solution
from tests.fixtures_iqm01 import F0, F1


@pytest.mark.parametrize("instance, expected_cost", [(F0, 10), (F1, 12)])
def test_iqm01_e1_e2_e3(instance, expected_cost):
    q = build_cvrp_qubo(instance, capacity_mode=CAPACITY_NONE)
    h, j, const, variables = qubo_to_ising(q)
    assert variables == list(range(q.n_variables))
    assert q.n_variables == (6 if instance is F0 else 12)
    assert q.n_quadratic_terms == (13 if instance is F0 else 47)

    energies = []
    for x in itertools.product((0, 1), repeat=q.n_variables):
        z = tuple(1 - 2 * bit for bit in x)
        qubo_energy = q.energy(x)
        assert abs(qubo_energy - ising_energy(h, j, const, z)) <= 1e-9
        energies.append((qubo_energy, x))

    minimum = min(value for value, _ in energies)
    optima = [x for value, x in energies if abs(value - minimum) <= 1e-9]
    exact = solve_exact(instance)
    assert exact.optimal_cost == expected_cost
    assert minimum == expected_cost
    assert len(optima) == 1
    assert len(optima) / 2**q.n_variables == pytest.approx(1 / 2**q.n_variables)

    for x in optima:
        decoded = decode_strict(q, x)
        assert decoded.routes is not None, decoded.defects
        verified = verify_solution(instance, decoded.routes)
        assert verified.ok, verified.violations
        assert verified.cost == expected_cost
