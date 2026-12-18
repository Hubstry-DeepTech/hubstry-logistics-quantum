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
from tools.iqm01_qaoa_offline import build_qaoa_circuit, normalize_ising, x_from_qiskit_bitstring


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
