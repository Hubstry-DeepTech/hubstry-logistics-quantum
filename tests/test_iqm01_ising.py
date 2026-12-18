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


@pytest.mark.parametrize("instance, expected_hits", [(F0, 4), (F1, 8)])
def test_e3b_decoded_metric_overcounts_relative_to_exact_p0(instance, expected_hits):
    """decode_strict ignora as variáveis u: várias configurações decodificam para o ótimo.

    A fração uniforme sob a métrica decodificada excede p0 = m / 2^N. O experimento
    registra isso como limitação; este teste fixa a propriedade.
    """
    q = build_cvrp_qubo(instance, capacity_mode=CAPACITY_NONE)
    optimum = min(q.energy(x) for x in itertools.product((0, 1), repeat=q.n_variables))
    hits = 0
    for x in itertools.product((0, 1), repeat=q.n_variables):
        decoded = decode_strict(q, x)
        if decoded.routes is None:
            continue
        checked = verify_solution(instance, decoded.routes)
        if checked.ok and abs(checked.cost - optimum) <= 1e-9:
            hits += 1
    n_u = sum(1 for variable in q.variables if variable[0] == "u")
    assert hits == expected_hits == 2**n_u
    assert hits / 2**q.n_variables > 1 / 2**q.n_variables
