"""Verificador independente (S04): rejeita omissao, duplicacao, capacidade, rota invalida, janelas."""

import copy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer.verifier import solution_cost, verify_solution  # noqa: E402
from s04_fixtures import F1, F3, make_vrptw  # noqa: E402


def codes(inst, routes, **kw):
    return verify_solution(inst, routes, **kw).codes


def test_aceita_solucao_valida_e_calcula_custo():
    res = verify_solution(F1, [[1, 2, 3]])
    assert res.ok and res.violations == () and res.cost == 12 and res.n_routes == 1
    assert solution_cost(F1, [[1, 2, 3]]) == 12
    assert verify_solution(F3, [[1, 2], [3]]).ok


def test_rejeita_omissao():
    assert codes(F1, [[1, 2]]) == ("OMISSION",)
    assert codes(F1, []) == ("OMISSION",)


def test_rejeita_duplicacao_inclusive_na_mesma_rota():
    assert codes(F3, [[1, 2], [2, 3]]) == ("DUPLICATION",)
    assert codes(F1, [[1, 2, 3, 3]]) == ("CAPACITY", "DUPLICATION")


def test_rejeita_excesso_de_capacidade():
    # 3+2+3 = 8 > 5
    assert "CAPACITY" in codes(F3, [[1, 2, 3]], max_vehicles=2)
    assert "CAPACITY" in codes(F3, [[1, 3], [2]])  # 3+3 = 6 > 5


def test_rejeita_rota_invalida():
    assert "ROUTE_INVALID" in codes(F1, [[1, 2, 3], []])          # rota vazia
    assert "ROUTE_INVALID" in codes(F1, [[0, 1, 2, 3]])            # deposito na rota
    assert "UNKNOWN_NODE" in codes(F1, [[1, 2, 3, 9]])             # no inexistente
    assert "ROUTE_INVALID" in codes(F1, [[1, 2, "3"]])             # nao inteiro
    assert "ROUTE_INVALID" in codes(F1, [[1, 2, True]])            # bool nao e no


def test_rejeita_mais_rotas_que_veiculos():
    assert "TOO_MANY_ROUTES" in codes(F1, [[1], [2], [3]])         # K=1
    assert "TOO_MANY_ROUTES" in codes(F3, [[1], [2], [3]])         # K=2
    assert verify_solution(F3, [[1], [2], [3]], max_vehicles=3).ok


def test_nao_altera_a_entrada():
    routes = [[1, 2], [3]]
    snap = copy.deepcopy(routes)
    verify_solution(F3, routes)
    assert routes == snap


# ---------------------------------------------------------------- VRPTW
M = [[0, 2, 4], [2, 0, 3], [4, 3, 0]]


def _tw(windows, service=(0, 1, 1), cap=10):
    return make_vrptw("tw", M, (0, 2, 2), cap, 2, windows, service)


def test_vrptw_aceita_e_espera_abertura_da_janela():
    inst = _tw([(0, 100), (5, 10), (0, 100)])
    # chega ao no 1 em t=2, espera ate 5, atende ate 6; segue ao 2: 6+3=9; volta: 10+4=14 <= 100
    assert verify_solution(inst, [[1, 2]]).ok


def test_vrptw_rejeita_janela_do_cliente():
    inst = _tw([(0, 100), (0, 1), (0, 100)])   # chega em t=2 > 1
    res = verify_solution(inst, [[1], [2]])
    assert not res.ok and res.codes == ("TIME_WINDOW",)


def test_vrptw_rejeita_retorno_tardio_ao_deposito():
    inst = _tw([(0, 5), (0, 100), (0, 100)])   # volta a 2+1+2=5 ok; rota [1,2]: 2+1+3+1+4=11>5
    assert verify_solution(inst, [[1], [2]]).ok is False  # [2]: 4+1+4=9 > 5
    assert "TIME_WINDOW" in codes(inst, [[1, 2]])
