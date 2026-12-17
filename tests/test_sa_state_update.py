"""
Regressao: atualizacao de estado do simulated annealing legado (S04).

Bug original: ao aceitar por Metropolis uma transicao PIOR (delta > 0),
``current_energy`` nao recebia ``new_energy``. O estado mudava, mas a energia de
referencia ficava obsoleta; o criterio de aceitacao e a "melhor energia"
registrada ficavam inconsistentes com o estado.

Invariante testado: a energia devolvida e a energia real do estado devolvido.
"""

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer.quantum_optimizer import QuboVRPOptimizer  # noqa: E402


def _opt(seed):
    rng = random.Random(1234)
    n = 8
    pts = [(rng.random() * 10, rng.random() * 10) for _ in range(n)]
    dist = [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for b in pts] for a in pts]
    demands = [0] + [rng.randint(3, 9) for _ in range(n - 1)]
    return QuboVRPOptimizer(dist, demands, seed=seed)


def test_sa_energia_devolvida_e_a_do_estado_devolvido():
    for seed in range(30):
        opt = _opt(seed)
        best, best_energy = opt._simulated_annealing_builtin()
        assert abs(best_energy - opt._energy(best)) < 1e-9, f"seed={seed}"


def test_sa_energia_de_referencia_igual_a_energia_real_do_estado_final():
    """Falha com o bug: a referencia fica obsoleta apos aceitar transicao pior."""
    stale = []
    for seed in range(40):
        opt = _opt(seed)
        opt._simulated_annealing_builtin()
        state, believed = opt._last_sa_state
        if abs(believed - opt._energy(state)) > 1e-9:
            stale.append(seed)
    assert not stale, f"energia de referencia obsoleta nas sementes: {stale}"
