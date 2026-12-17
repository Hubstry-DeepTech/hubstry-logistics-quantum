"""
Contraexemplo da formulacao LEGADA (S04) - requer ``dimod`` (pulado se ausente).

O BQM legado de ``QuboVRPOptimizer._build_bqm`` e enumerado com o ExactSolver
do dimod (6 variaveis). O unico minimo global atribui CADA cliente aos DOIS
veiculos (duplicacao): o verificador independente rejeita, e o decodificador
legado repara em silencio (sobrescreve a atribuicao e parece completa).
"""

import os
import sys
import warnings

import pytest

dimod = pytest.importorskip("dimod")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer.quantum_optimizer import QuboVRPOptimizer  # noqa: E402
from core_layer.verifier import verify_solution  # noqa: E402
from s04_fixtures import F3, make_cvrp  # noqa: E402


def test_minimo_global_do_bqm_legado_e_inviavel_e_o_decodificador_legado_repara_em_silencio():
    # a formulacao legada usa VEHICLE_CAPACITY=20 (constante global)
    inst = make_cvrp("legacy-probe-C20", F3.matrix, (0, 3, 2, 3), 20, 2)
    opt = QuboVRPOptimizer([list(r) for r in inst.matrix], list(inst.demands), seed=42)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        bqm = opt._build_bqm()
    lowest = dimod.ExactSolver().sample(bqm).lowest()
    assert len(bqm.variables) == opt.n_vehicles * (opt.n_nodes - 1) == 6
    assert len(lowest) == 1
    sample = next(iter(lowest.samples()))

    raw_routes = []
    for v in range(opt.n_vehicles):
        r = [i for i in range(1, opt.n_nodes) if sample.get(f"x_{v}_{i}", 0) == 1]
        if r:
            raw_routes.append(r)
    verdict = verify_solution(inst, raw_routes)
    assert not verdict.ok and verdict.codes == ("DUPLICATION",)
    assert raw_routes == [[1, 2, 3], [1, 2, 3]]          # todos os clientes nos dois veiculos

    # decodificacao legada de _solve_dwave: sobrescreve e parece uma atribuicao valida
    assign = [0] * opt.n_nodes
    for v in range(opt.n_vehicles):
        for i in range(1, opt.n_nodes):
            if sample.get(f"x_{v}_{i}", 0) == 1:
                assign[i] = v
    legacy_routes = [[i for i in range(1, opt.n_nodes) if assign[i] == v] for v in range(opt.n_vehicles)]
    legacy_routes = [r for r in legacy_routes if r]
    assert verify_solution(inst, legacy_routes).ok       # a violacao foi escondida
