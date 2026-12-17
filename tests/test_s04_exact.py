"""Referencia exata (enumeracao) e verificacao cruzada opcional com CP-SAT (S04)."""

import itertools
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer.exact_cvrp import (  # noqa: E402
    MAX_CUSTOMERS,
    cpsat_optimal_cost,
    enumerate_feasible_solutions,
    solve_exact,
)
from core_layer.verifier import verify_solution  # noqa: E402
from s04_fixtures import F1, F2, F2B, F3, make_cvrp  # noqa: E402


def test_f1_otimo_calculado_a_mao():
    # custos das 6 permutacoes (matriz assimetrica): 12, 20, 18, 21, 15, 16
    res = solve_exact(F1)
    assert res.n_feasible == 6 and res.optimal_cost == 12
    assert res.optimal_solutions == frozenset({frozenset({(1, 2, 3)})})
    assert sorted(res.all_solutions.values()) == [12, 15, 16, 18, 20, 21]


def test_capacidade_impede_compartilhar_rota():
    res = solve_exact(F2)           # 4+3 > 5: so {1},{2}
    assert res.n_feasible == 1 and res.optimal_cost == 18


def test_limite_de_veiculos_e_respeitado():
    res = solve_exact(F2B)          # K=2, C=7: {1,2} em 2 ordens + {1},{2}
    assert res.n_feasible == 3
    one_vehicle = solve_exact(F2B, max_vehicles=1)
    assert one_vehicle.n_feasible == 2
    assert all(len(s) == 1 for s in one_vehicle.all_solutions)


def test_toda_solucao_enumerada_passa_no_verificador_e_o_resto_nao():
    allsol = enumerate_feasible_solutions(F3)
    for sol, cost in allsol.items():
        ver = verify_solution(F3, [list(r) for r in sol])
        assert ver.ok and ver.cost == cost
    # forca bruta independente: atribuicoes de rotulos a 3 clientes em <=2 rotas
    customers = (1, 2, 3)
    accepted = set()
    for labels in itertools.product(range(2), repeat=3):
        for orders in itertools.product(*[itertools.permutations([c for c, l in zip(customers, labels) if l == v]) for v in range(2)]):
            routes = [list(o) for o in orders if o]
            if verify_solution(F3, routes).ok:
                accepted.add(frozenset(tuple(r) for r in routes))
    assert accepted == set(allsol)


def test_limite_de_tamanho_da_referencia():
    n = MAX_CUSTOMERS + 1
    big = make_cvrp("big", [[0 if i == j else 1 for j in range(n + 1)] for i in range(n + 1)],
                    (0,) + (1,) * n, 100, 2)
    with pytest.raises(ValueError):
        solve_exact(big)


def test_sem_solucao_viavel():
    # 3 clientes de demanda 4 com C=5 e 2 veiculos: impossivel
    inst = make_cvrp("inviavel", [[0, 1, 1, 1], [1, 0, 1, 1], [1, 1, 0, 1], [1, 1, 1, 0]],
                     (0, 4, 4, 4), 5, 2)
    res = solve_exact(inst)
    assert res.optimal_cost is None and res.n_feasible == 0


@pytest.mark.parametrize("inst", [F1, F2, F2B, F3])
def test_cpsat_confirma_o_otimo_da_enumeracao(inst):
    pytest.importorskip("ortools")
    assert cpsat_optimal_cost(inst) == solve_exact(inst).optimal_cost
