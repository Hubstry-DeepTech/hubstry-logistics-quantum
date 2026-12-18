from __future__ import annotations

import pytest

qiskit = pytest.importorskip("qiskit")
pytest.importorskip("iqm.qiskit_iqm")

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from iqm.qiskit_iqm import IQMFakeGarnet

from core_layer.qubo_cvrp import CAPACITY_NONE, build_cvrp_qubo
from core_layer.qubo_ising import qubo_to_ising
from tests.fixtures_iqm01 import F0, F1
import json
import math
import random
from pathlib import Path

import numpy as np

from tools.iqm01_qaoa_offline import (
    build_qaoa_circuit,
    enumerate_optima,
    noiseless_probabilities,
    normalize_ising,
    run_noisy,
    select_grid_parameters,
    x_from_qiskit_bitstring,
)

ROOT = Path(__file__).resolve().parents[1]
GRID_JSON = ROOT / "experiments" / "iqm" / "IQM-01" / "results" / "statevector_grid.json"


@pytest.mark.parametrize("x", [
    (1,) + (0,) * 11,
    (0,) * 11 + (1,),
    (1, 0, 1, 1, 0, 0, 1, 0, 0, 1, 0, 1),
])
def test_e4_qiskit_bit_order_before_and_after_fake_backend_transpilation(x):
    n_variables = len(x)
    circuit = QuantumCircuit(n_variables, n_variables)
    for index, bit in enumerate(x):
        if bit:
            circuit.x(index)
    circuit.measure(range(n_variables), range(n_variables))
    initial_layout = list(range(8, 8 + n_variables))
    transpiled = transpile(circuit, IQMFakeGarnet(), optimization_level=3, initial_layout=initial_layout)
    layout = transpiled.layout.initial_layout
    for index, physical in enumerate(initial_layout):
        assert layout[circuit.qubits[index]] == physical
    counts = AerSimulator().run(transpiled, shots=32, seed_simulator=1).result().get_counts()
    assert len(counts) == 1
    assert x_from_qiskit_bitstring(next(iter(counts)), n_variables) == x


def test_e5_zero_angles_produce_uniform_statevector():
    q = build_cvrp_qubo(F0, capacity_mode=CAPACITY_NONE)
    h_raw, j_raw, _, _ = qubo_to_ising(q)
    h, j, _ = normalize_ising(h_raw, j_raw)
    circuit = build_qaoa_circuit(q.n_variables, h, j, gamma=0.0, beta=0.0, measure=False)
    probabilities = Statevector.from_instruction(circuit).probabilities()
    assert probabilities.tolist() == pytest.approx([1 / 2**q.n_variables] * 2**q.n_variables, abs=1e-12)


# ---------------------------------------------------------------------------
# E8: simulador NumPy contra Qiskit Statevector
# ---------------------------------------------------------------------------
def _qiskit_probabilities(n, h, j, gamma, beta):
    circuit = build_qaoa_circuit(n, h, j, gamma, beta, measure=False)
    return Statevector.from_instruction(circuit).probabilities()


def test_e8a_numpy_simulator_matches_qiskit_on_random_hamiltonians():
    rng = random.Random(20261218)
    for n in range(1, 7):
        for _ in range(3):
            h = {i: rng.uniform(-1, 1) for i in range(n)}
            pairs = [(a, b) for a in range(n) for b in range(a + 1, n)]
            j = {pair: rng.uniform(-1, 1) for pair in pairs if rng.random() < 0.7}
            for _ in range(10):
                gamma, beta = rng.uniform(0.05, 2 * math.pi), rng.uniform(0.05, math.pi)
                got = noiseless_probabilities(n, h, j, gamma, beta)
                want = _qiskit_probabilities(n, h, j, gamma, beta)
                assert np.max(np.abs(got - want)) <= 1e-10, (n, h, j, gamma, beta)


def test_e8b_single_qubit_analytic_case():
    gamma, beta, h = 0.9, 0.4, 0.7
    expected = 0.5 * (1 + math.sin(2 * beta) * math.sin(2 * gamma * h))
    assert expected == pytest.approx(0.8415, abs=1e-4)
    got = noiseless_probabilities(1, {0: h}, {}, gamma, beta)
    assert got[0] == pytest.approx(expected, abs=1e-4)
    assert got.sum() == pytest.approx(1.0, abs=1e-12)


def _instance(instance):
    q = build_cvrp_qubo(instance, capacity_mode=CAPACITY_NONE)
    h_raw, j_raw, _, _ = qubo_to_ising(q)
    h, j, _ = normalize_ising(h_raw, j_raw)
    _, optima = enumerate_optima(q)
    energies = np.array([
        q.energy(tuple((state >> i) & 1 for i in range(q.n_variables)))
        for state in range(1 << q.n_variables)
    ])
    optimal = np.array([sum(bit << i for i, bit in enumerate(x)) for x in optima])
    return q, h, j, optima, energies, optimal


def _grid_angles(gamma_index, beta_index):
    return 2 * math.pi * gamma_index / 64, math.pi * beta_index / 64


@pytest.mark.parametrize("instance", [F0, F1], ids=["F0", "F1"])
def test_e8c_real_instances_distribution_energy_and_selected_pairs(instance):
    q, h, j, optima, energies, optimal = _instance(instance)
    rows, oracle, energy_pair = select_grid_parameters(q, h, j, optima)

    control_rng = random.Random(7)
    control = (control_rng.uniform(0, 2 * math.pi), control_rng.uniform(0, math.pi))
    angles = [
        (oracle["gamma"], oracle["beta"]),
        (energy_pair["gamma"], energy_pair["beta"]),
        control,
        *[_grid_angles(g, b) for g, b in [(1, 1), (7, 40), (20, 33), (41, 9), (63, 63), (32, 17)]],
    ]
    assert len(angles) >= 3 + 5
    for gamma, beta in angles:
        got = noiseless_probabilities(q.n_variables, h, j, gamma, beta)
        want = _qiskit_probabilities(q.n_variables, h, j, gamma, beta)
        assert np.max(np.abs(got - want)) <= 1e-10
        assert abs(float(got @ energies) - float(want @ energies)) <= 1e-9

    # Segunda implementação (Qiskit) dos pares escolhidos pela grade.
    def qiskit_row(gi, bi):
        gamma, beta = _grid_angles(gi % 64, bi % 64)
        probabilities = _qiskit_probabilities(q.n_variables, h, j, gamma, beta)
        return float(probabilities[optimal].sum()), float(probabilities @ energies)

    if instance is F0:
        table = {(gi, bi): qiskit_row(gi, bi) for gi in range(64) for bi in range(64)}
        best_p = max(value[0] for value in table.values())
        best_e = min(value[1] for value in table.values())
        o_key = (oracle["gamma_index"], oracle["beta_index"])
        e_key = (energy_pair["gamma_index"], energy_pair["beta_index"])
        assert abs(table[o_key][0] - best_p) <= 1e-12
        assert abs(table[e_key][1] - best_e) <= 1e-12
        # Âncora independente da revisão: máximo real de F0 em gamma=5, beta=56.
        assert o_key == (5, 56)
        assert best_p == pytest.approx(0.0907, abs=5e-4)
    else:
        for pair, column in ((oracle, 0), (energy_pair, 1)):
            gi, bi = pair["gamma_index"], pair["beta_index"]
            center = qiskit_row(gi, bi)[column]
            assert center == pytest.approx(pair["p_opt" if column == 0 else "expected_qubo_energy"], abs=1e-9)
            for dg in (-1, 0, 1):
                for db in (-1, 0, 1):
                    other = qiskit_row(gi + dg, bi + db)[column]
                    assert (center >= other - 1e-12) if column == 0 else (center <= other + 1e-12)

    # Se já existe um artefato gerado pelo workflow, o relatório deve coincidir.
    if GRID_JSON.exists():
        label = "F0" if instance is F0 else "F1"
        reported = json.loads(GRID_JSON.read_text(encoding="utf-8"))[label]
        assert reported["oracle_P_opt"]["gamma_index"] == oracle["gamma_index"]
        assert reported["oracle_P_opt"]["beta_index"] == oracle["beta_index"]
        assert reported["energy"]["gamma_index"] == energy_pair["gamma_index"]
        assert reported["energy"]["beta_index"] == energy_pair["beta_index"]


def test_e9_noisy_simulation_seeds_are_effective():
    """O IQMFakeBackend.run descarta seed_simulator; run_noisy deve torná-la efetiva."""
    backend = IQMFakeGarnet()
    circuit = QuantumCircuit(4, 4)
    circuit.h(range(4))
    circuit.rzz(0.7, 0, 1)
    circuit.rx(0.5, range(4))
    circuit.measure(range(4), range(4))
    transpiled = transpile(circuit, backend, optimization_level=3, seed_transpiler=11)
    first = run_noisy(backend, transpiled, 2000, 101)
    again = run_noisy(backend, transpiled, 2000, 101)
    other = run_noisy(backend, transpiled, 2000, 202)
    assert first == again
    assert first != other
    assert sum(first.values()) == 2000
