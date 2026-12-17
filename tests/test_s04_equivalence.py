"""
Equivalencia por ENUMERACAO COMPLETA (S04) - criterios de aceite:

  E1 conjunto viavel e energia == custo; E2 minimos globais == otimos exatos;
  E3 separacao estrita (min E inviavel > min E viavel; empate = falha);
  sem reparo silencioso; contraexemplos registrados.

Cada fixture tem N <= 22 variaveis binarias (<= 4,2 milhoes de configuracoes).
Controles negativos garantem que a validacao CONSEGUE falhar.
"""

import os
import sys

import pytest

pytest.importorskip("numpy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer.qubo_cvrp import CAPACITY_EQUALITY_NO_SLACK, build_cvrp_qubo  # noqa: E402
from core_layer.qubo_validation import validate_equivalence  # noqa: E402
from s04_fixtures import F1, F2, F2B, F3  # noqa: E402

EXPECTED = {
    # nome: (otimo exato, n viaveis exatos, n otimos exatos)
    "F1-n3-K1-asym": (12, 6, 1),
    "F2-n2-K2-cap-binds": (18, 1, 1),
    "F2b-n2-K2-share": (11, 3, 1),
    "F3-n3-K2-sym-N22": (18, 4, 2),
}


@pytest.mark.parametrize("inst", [F1, F2, F2B, F3], ids=lambda i: i.instance_id)
def test_formulacao_corrigida_passa_nos_criterios_E1_E2_E3(inst):
    q = build_cvrp_qubo(inst)
    rep = validate_equivalence(inst, q)
    assert rep.counterexamples == []
    assert rep.e1_feasible_set_equal and rep.e1_energy_equals_cost
    assert rep.e2_minima_equal_optima
    assert rep.e3_strict_separation and rep.min_energy_inviable > rep.min_energy_viable
    opt, n_feas, n_opt = EXPECTED[inst.instance_id]
    assert rep.exact_optimal_cost == opt and rep.qubo_min_energy == opt
    assert rep.exact_n_feasible == n_feas and rep.exact_n_optimal == n_opt
    assert rep.n_global_minima_solutions == n_opt
    assert rep.n_feasible_solutions_found_in_qubo == n_feas
    assert rep.n_configurations == 2 ** q.n_variables
    assert rep.passed


def test_minimos_globais_degenerados_por_simetria_de_veiculo_e_codigo_da_folga():
    """Mais configuracoes que solucoes: simetria de veiculos e folga nao unica."""
    q = build_cvrp_qubo(F3)
    rep = validate_equivalence(F3, q)
    assert rep.n_global_minima_configs > rep.n_global_minima_solutions >= 1


# ----------------------------------------------------------- controles negativos
def test_controle_negativo_penalidade_insuficiente_e_detectada():
    for inst in (F1, F3):
        q = build_cvrp_qubo(inst, penalty=1)
        rep = validate_equivalence(inst, q)
        assert not rep.passed
        assert not rep.e2_minima_equal_optima and not rep.e3_strict_separation
        assert rep.qubo_min_energy < rep.exact_optimal_cost       # minimo abaixo do otimo
        assert any("inviavel" in c for c in rep.counterexamples)


def test_controle_negativo_capacidade_como_igualdade_sem_folga_e_detectada():
    for inst in (F2B, F3):
        q = build_cvrp_qubo(inst, capacity_mode=CAPACITY_EQUALITY_NO_SLACK)
        rep = validate_equivalence(inst, q)
        assert not rep.passed and not rep.e1_feasible_set_equal
        assert rep.n_configs_consistent == 0       # nenhuma solucao viavel representada
        assert any("nao representada" in c for c in rep.counterexamples)


def test_falso_positivo_documentado_igualdade_passa_quando_carga_total_igual_a_C():
    """F1 tem demanda total 7 == C: a igualdade coincide com a desigualdade.

    Por isso um unico fixture nao basta: a suite precisa de instancias em que
    o veiculo NAO fecha a capacidade (F2b, F3).
    """
    q = build_cvrp_qubo(F1, capacity_mode=CAPACITY_EQUALITY_NO_SLACK)
    assert validate_equivalence(F1, q).passed


def test_limite_de_variaveis_da_enumeracao():
    from core_layer.qubo_validation import MAX_VARIABLES

    assert MAX_VARIABLES >= 22
    q = build_cvrp_qubo(F3)
    assert q.n_variables <= MAX_VARIABLES


# ----------------------------------------------- capacity_mode="none" (E2-B)
def test_modo_sem_capacidade_so_quando_toda_rota_cabe_e_e_validado_por_enumeracao():
    """F1 (soma 7 <= C=7, K=1) e F2b (soma 7 <= C=7, K=2): a capacidade nunca limita.

    O modo 'none' omite o termo e a folga; E1-E3 devem continuar valendo, com N menor.
    """
    from core_layer.qubo_cvrp import CAPACITY_NONE, FormulationError

    for inst in (F1, F2B):
        full = build_cvrp_qubo(inst)
        none = build_cvrp_qubo(inst, capacity_mode=CAPACITY_NONE)
        assert none.n_variables == full.n_variables - none.n_vehicles * len(full.slack_coeffs)
        rep = validate_equivalence(inst, none)
        assert rep.passed and rep.counterexamples == []
        assert rep.exact_optimal_cost == rep.qubo_min_energy
    with pytest.raises(FormulationError):      # F3: soma 8 > C=5 -> a capacidade limita; recusa
        build_cvrp_qubo(F3, capacity_mode=CAPACITY_NONE)
