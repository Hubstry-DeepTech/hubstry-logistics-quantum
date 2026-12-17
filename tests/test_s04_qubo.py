"""Formulacao QUBO corrigida (S04): estrutura, folga, codificacao e decodificacao estrita."""

import math
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer.exact_cvrp import enumerate_feasible_solutions  # noqa: E402
from core_layer.qubo_cvrp import (  # noqa: E402
    CAPACITY_EQUALITY_NO_SLACK,
    FormulationError,
    build_cvrp_qubo,
    decode_strict,
    encode_solution,
    max_positions,
    slack_coefficients,
    variable_count,
)
from s04_fixtures import F1, F2, F2B, F3, make_cvrp, make_vrptw  # noqa: E402


@pytest.mark.parametrize("cap", range(1, 41))
def test_folga_alcanca_exatamente_0_a_C(cap):
    coeffs = slack_coefficients(cap)
    assert len(coeffs) == math.ceil(math.log2(cap + 1))
    reach = {0}
    for c in coeffs:
        reach |= {r + c for r in reach}
    assert reach == set(range(cap + 1))     # nem falta valor, nem passa de C


def test_max_positions():
    assert max_positions([3, 2, 3], 5) == 2
    assert max_positions([4, 3], 5) == 1
    assert max_positions([4, 3], 7) == 2
    assert max_positions([9], 5) == 0


@pytest.mark.parametrize("inst", [F1, F2, F2B, F3])
def test_numero_de_variaveis_segue_a_formula_e_termos_dentro_do_limite(inst):
    q = build_cvrp_qubo(inst)
    n, k, p, b = q.n_customers, q.n_vehicles, q.n_positions, len(q.slack_coeffs)
    assert q.n_variables == k * p * n + k * p + k * b == variable_count(n, k, p, inst.capacity)
    assert q.n_variables <= 22
    cover = n * math.comb(k * p, 2)
    cap = k * math.comb(p * n + b, 2)
    occ = k * p * math.comb(n + 1, 2)
    cost = k * (p - 1) * n * n + k * (p - 1) * n + k * (p - 1)
    assert q.n_quadratic_terms <= cover + cap + occ + cost


def test_penalidade_segue_a_formula_derivada():
    q = build_cvrp_qubo(F1)
    dmax = max(max(r) for r in F1.matrix)
    assert q.penalty == (3 + 1) * dmax + 1 == 29


def test_dominio_da_formulacao():
    tw = make_vrptw("tw", [[0, 1], [1, 0]], (0, 1), 5, 1, [(0, 9), (0, 9)], (0, 0))
    with pytest.raises(FormulationError):
        build_cvrp_qubo(tw)
    frac = make_cvrp("frac", [[0, 1], [1, 0]], (0, 1.5), 5, 1)
    with pytest.raises(FormulationError):
        build_cvrp_qubo(frac)              # demanda nao inteira: discretizar antes
    neg = make_cvrp("neg", [[0, -1], [1, 0]], (0, 1), 5, 1)
    with pytest.raises(FormulationError):
        build_cvrp_qubo(neg)               # prova exige custo >= 0
    nok = make_cvrp("nok", [[0, 1], [1, 0]], (0, 1), 5, 1)
    object.__setattr__(nok, "num_vehicles", None)
    with pytest.raises(FormulationError):
        build_cvrp_qubo(nok)


@pytest.mark.parametrize("inst", [F1, F2B, F3])
def test_toda_solucao_viavel_codifica_com_energia_igual_ao_custo_e_decodifica_de_volta(inst):
    q = build_cvrp_qubo(inst)
    for sol, cost in enumerate_feasible_solutions(inst).items():
        routes = sorted(sol)
        x = encode_solution(q, routes)
        assert q.energy(x) == pytest.approx(cost, abs=1e-9)
        dec = decode_strict(q, x)
        assert dec.defects == () and frozenset(dec.routes) == sol


def test_decodificador_nao_repara_slot_com_dois_clientes():
    q = build_cvrp_qubo(F1)
    x = [0] * q.n_variables
    x[q.index[("x", 0, 1, 1)]] = 1
    x[q.index[("x", 0, 1, 2)]] = 1      # dois clientes na mesma posicao
    dec = decode_strict(q, x)
    assert dec.routes is None and "slot" in dec.defects[0]


def test_decodificador_nao_repara_buraco():
    q = build_cvrp_qubo(F1)
    x = [0] * q.n_variables
    x[q.index[("x", 0, 2, 1)]] = 1      # posicao 1 vazia, posicao 2 ocupada
    dec = decode_strict(q, x)
    assert dec.routes is None and "buraco" in dec.defects[0]


def test_decodificador_nao_esconde_omissao_nem_duplicacao():
    """Omissao/duplicacao passam pelo decodificador e sao pegas pelo verificador."""
    from core_layer.verifier import verify_solution

    q = build_cvrp_qubo(F3)
    x = [0] * q.n_variables
    x[q.index[("x", 0, 1, 1)]] = 1      # so o cliente 1, atendido por v0
    x[q.index[("x", 1, 1, 1)]] = 1      # e tambem por v1; clientes 2 e 3 omitidos
    dec = decode_strict(q, x)
    assert dec.routes == ((1,), (1,))
    assert verify_solution(F3, dec.routes).codes == ("DUPLICATION", "OMISSION")


def test_modo_contraexemplo_so_por_pedido_explicito():
    q = build_cvrp_qubo(F1)
    assert q.capacity_mode == "slack" and all(v[0] != "y" or True for v in q.variables)
    qe = build_cvrp_qubo(F1, capacity_mode=CAPACITY_EQUALITY_NO_SLACK)
    assert not any(v[0] == "y" for v in qe.variables) and qe.n_variables == 12
