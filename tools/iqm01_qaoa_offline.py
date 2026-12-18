"""IQM-01: experimento QAOA p=1 somente em simuladores locais.

Este módulo não instancia clientes ou provedores remotos. O backend falso é
usado somente como alvo de transpilaçao e perfil de ruído local.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import os
import platform
import random
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import distributions, version
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from core_layer.exact_cvrp import solve_exact
from core_layer.qubo_cvrp import CAPACITY_NONE, CVRPQubo, build_cvrp_qubo, decode_strict
from core_layer.qubo_ising import qubo_to_ising
from core_layer.qubo_sa import sample_qubo
from core_layer.verifier import verify_solution
from tests.fixtures_iqm01 import F0, F1

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "iqm" / "IQM-01"
PREREG_PATH = EXPERIMENT / "preregistration.json"
SHOTS_PER_SEED = 4000
NOISY_SEEDS = (101, 202, 303)
LAYOUT_SEEDS = (11, 23, 37, 41, 53)


def x_from_qiskit_bitstring(bitstring: str, n_variables: int) -> tuple[int, ...]:
    """Lê a convenção Qiskit: qubit/clbit 0 fica no caractere mais à direita."""
    compact = bitstring.replace(" ", "")
    if len(compact) != n_variables or set(compact) - {"0", "1"}:
        raise ValueError(f"bitstring inválida para {n_variables} variáveis: {bitstring!r}")
    return tuple(int(compact[-1 - index]) for index in range(n_variables))


def normalize_ising(h: Mapping[int, float], j: Mapping[tuple[int, int], float]):
    scale = max((abs(value) for value in itertools.chain(h.values(), j.values())), default=0.0)
    if scale == 0:
        raise ValueError("Hamiltoniano Ising nulo não pode ser normalizado")
    return ({index: value / scale for index, value in h.items()},
            {pair: value / scale for pair, value in j.items()}, scale)


def build_qaoa_circuit(
    n_variables: int,
    h: Mapping[int, float],
    j: Mapping[tuple[int, int], float],
    gamma: float,
    beta: float,
    *,
    measure: bool,
):
    """Constrói |+>^N, custo Ising normalizado e mistura RX(2β)."""
    from qiskit import QuantumCircuit

    circuit = QuantumCircuit(n_variables, n_variables if measure else 0)
    circuit.h(range(n_variables))
    for index in sorted(h):
        if h[index]:
            circuit.rz(2.0 * gamma * h[index], index)
    for (left, right), coefficient in sorted(j.items()):
        if coefficient:
            circuit.rzz(2.0 * gamma * coefficient, left, right)
    for index in range(n_variables):
        circuit.rx(2.0 * beta, index)
    if measure:
        circuit.measure(range(n_variables), range(n_variables))
    return circuit


def noiseless_probabilities(
    n_variables: int,
    h: Mapping[int, float],
    j: Mapping[tuple[int, int], float],
    gamma: float,
    beta: float,
) -> np.ndarray:
    """Vetor de estado p=1, calculado localmente para a grade completa.

    Os índices e ``z`` usam ``int64`` COM SINAL. Com ``uint32``, ``1 - 2*bit``
    daria 4294967295 em vez de -1 (defeito da execução 50294090960).
    """
    indices = np.arange(1 << n_variables, dtype=np.int64)
    z = [1 - 2 * ((indices >> index) & 1) for index in range(n_variables)]
    if any(array.dtype.kind != "i" for array in z):
        raise TypeError("z deve ser inteiro com sinal")
    energy = np.zeros(1 << n_variables, dtype=np.float64)
    for index, value in h.items():
        energy += value * z[index]
    for (left, right), value in j.items():
        energy += value * z[left] * z[right]
    state = np.exp(-1j * gamma * energy) / math.sqrt(1 << n_variables)
    cos_beta, sin_beta = math.cos(beta), -1j * math.sin(beta)
    for qubit in range(n_variables):
        view = state.reshape(-1, 2, 1 << qubit)
        zero, one = view[:, 0, :].copy(), view[:, 1, :].copy()
        view[:, 0, :] = cos_beta * zero + sin_beta * one
        view[:, 1, :] = sin_beta * zero + cos_beta * one
    return np.abs(state) ** 2


def enumerate_optima(q: CVRPQubo) -> tuple[float, list[tuple[int, ...]]]:
    rows = [(q.energy(x), x) for x in itertools.product((0, 1), repeat=q.n_variables)]
    minimum = min(value for value, _ in rows)
    return minimum, [x for value, x in rows if abs(value - minimum) <= 1e-9]


def select_grid_parameters(q: CVRPQubo, h: Mapping[int, float], j: Mapping[tuple[int, int], float], optima):
    """Executa e registra a grade pré-registrada em vetor de estado sem ruído."""
    optimal_indices = np.array([sum(bit << index for index, bit in enumerate(x)) for x in optima])
    states = np.arange(1 << q.n_variables)
    unnormalized_energy = np.array([q.energy(tuple((state >> i) & 1 for i in range(q.n_variables))) for state in states])
    rows: list[dict[str, float]] = []
    oracle_choice = None
    energy_choice = None
    for gamma_index in range(64):
        gamma = 2 * math.pi * gamma_index / 64
        for beta_index in range(64):
            beta = math.pi * beta_index / 64
            probabilities = noiseless_probabilities(q.n_variables, h, j, gamma, beta)
            p_opt = float(probabilities[optimal_indices].sum())
            expected_energy = float(probabilities @ unnormalized_energy)
            row = {
                "gamma_index": gamma_index, "beta_index": beta_index,
                "gamma": gamma, "beta": beta, "p_opt": p_opt,
                "expected_qubo_energy": expected_energy,
            }
            rows.append(row)
            if oracle_choice is None or p_opt > oracle_choice["p_opt"] + 1e-15:
                oracle_choice = row
            if energy_choice is None or expected_energy < energy_choice["expected_qubo_energy"] - 1e-12:
                energy_choice = row
    assert oracle_choice is not None and energy_choice is not None
    return rows, oracle_choice, energy_choice


def two_qubit_depth(circuit) -> int:
    return circuit.depth(filter_function=lambda instruction: len(instruction.qubits) == 2)


def transpile_selected(circuit, backend):
    from qiskit import transpile

    candidates = []
    for seed in LAYOUT_SEEDS:
        transpiled = transpile(circuit, backend=backend, optimization_level=3, seed_transpiler=seed)
        record = {
            "seed": seed,
            "layout": str(transpiled.layout),
            "cz": int(transpiled.count_ops().get("cz", 0)),
            "two_qubit_depth": int(two_qubit_depth(transpiled)),
            "depth": int(transpiled.depth()),
            "physical_qubits": [int(value) for value in transpiled.layout.initial_index_layout(filter_ancillas=True)],
        }
        candidates.append((record, transpiled))
    record, selected = min(candidates, key=lambda item: (
        item[0]["cz"], item[0]["two_qubit_depth"], item[0]["depth"], item[0]["seed"]
    ))
    return selected, record, [item[0] for item in candidates]


def wilson_interval(successes: int, trials: int) -> list[float]:
    if trials == 0:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    radius = z * math.sqrt((p * (1 - p) + z * z / (4 * trials)) / trials) / denominator
    return [center - radius, center + radius]


def _log_choose(n: int, k: int) -> float:
    if k < 0 or k > n:
        return -math.inf
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def _logsumexp(values: Iterable[float]) -> float:
    values = list(values)
    maximum = max(values)
    return maximum + math.log(sum(math.exp(value - maximum) for value in values))


def binomial_sf(successes: int, trials: int, probability: float) -> float:
    if successes <= 0:
        return 1.0
    if successes > trials:
        return 0.0
    if probability <= 0:
        return 0.0
    if probability >= 1:
        return 1.0
    logs = [_log_choose(trials, value) + value * math.log(probability) +
            (trials - value) * math.log1p(-probability) for value in range(successes, trials + 1)]
    return min(1.0, math.exp(_logsumexp(logs)))


def fisher_one_sided(oracle_successes: int, control_successes: int, trials: int) -> float:
    total_successes = oracle_successes + control_successes
    highest = min(trials, total_successes)
    lowest = max(0, total_successes - trials)
    denominator = _log_choose(2 * trials, total_successes)
    logs = [_log_choose(trials, value) + _log_choose(trials, total_successes - value) - denominator
            for value in range(max(oracle_successes, lowest), highest + 1)]
    return min(1.0, math.exp(_logsumexp(logs)))


def evaluate_counts(q: CVRPQubo, instance, optimum: float, counts: Mapping[str, int],
                    optimum_strings: Iterable[str] | None = None) -> dict[str, Any]:
    total = sum(counts.values())
    optimal = feasible = 0
    weighted_energy = 0.0
    weighted_gap = 0.0
    for bitstring, count in counts.items():
        x = x_from_qiskit_bitstring(bitstring, q.n_variables)
        weighted_energy += count * q.energy(x)
        decoded = decode_strict(q, x)
        if decoded.routes is None:
            continue
        checked = verify_solution(instance, decoded.routes)
        if not checked.ok or checked.cost is None:
            continue
        feasible += count
        gap = checked.cost - optimum
        weighted_gap += count * gap
        if abs(gap) <= 1e-9:
            optimal += count
    extra: dict[str, Any] = {}
    if optimum_strings is not None:
        # Exploratório: configuração exata (N bits) do mínimo do QUBO, a mesma noção usada
        # na grade sem ruído e em p0. ``p_opt`` (pré-registrado) conta qualquer bitstring que
        # decodifica para uma rota ótima, e ``decode_strict`` ignora as variáveis ``u``.
        strings = set(optimum_strings)
        exact = sum(count for key, count in counts.items() if key in strings)
        extra = {"exact_optimal_count": exact,
                 "p_exact_opt": exact / total if total else 0.0,
                 "p_exact_opt_wilson_95": wilson_interval(exact, total)}
    return {
        **extra,
        "shots": total,
        "optimal_count": optimal,
        "p_opt": optimal / total if total else 0.0,
        "p_opt_wilson_95": wilson_interval(optimal, total),
        "feasible_count": feasible,
        "feasible_rate": feasible / total if total else 0.0,
        "mean_qubo_energy": weighted_energy / total if total else None,
        "mean_optimality_gap_feasible": weighted_gap / feasible if feasible else None,
    }


def run_noisy(backend, circuit, shots: int, seed: int) -> dict[str, int]:
    """Simulação local com o modelo de ruído do ``IQMFakeGarnet`` e semente efetiva.

    ``IQMFakeBackend.run`` repassa somente ``shots`` ao Aer e descarta ``seed_simulator``;
    por isso as sementes pré-registradas não eram aplicadas. Aqui valida-se o circuito
    como o backend faz e usa-se o mesmo ``AerSimulator(noise_model=...)`` com a semente.
    """
    from iqm.qiskit_iqm import validate_circuit
    from qiskit_aer import AerSimulator

    validate_circuit(circuit, backend)
    result = AerSimulator(noise_model=backend.noise_model).run(circuit, shots=shots, seed_simulator=seed).result()
    return {str(key): int(value) for key, value in result.get_counts().items()}


def decoded_uniform_reference(q: CVRPQubo, instance, optimum: float) -> dict[str, Any]:
    """Fração das 2^N configurações que decodificam e verificam com o custo ótimo.

    É P(ótimo) esperado de uma distribuição uniforme sob a métrica decodificada
    (pré-registrada), a ser comparado a ``p0 = m / 2^N`` (configuração exata).
    """
    hits = 0
    for x in itertools.product((0, 1), repeat=q.n_variables):
        decoded = decode_strict(q, x)
        if decoded.routes is None:
            continue
        checked = verify_solution(instance, decoded.routes)
        if checked.ok and checked.cost is not None and abs(checked.cost - optimum) <= 1e-9:
            hits += 1
    return {"configs_decoding_to_optimum": hits, "fraction": hits / 2**q.n_variables}


def aggregate_noisy(backend, circuit, n_variables: int) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    aggregate: Counter[str] = Counter()
    per_seed: dict[str, dict[str, int]] = {}
    for seed in NOISY_SEEDS:
        counts = run_noisy(backend, circuit, SHOTS_PER_SEED, seed)
        if sum(counts.values()) != SHOTS_PER_SEED:
            raise RuntimeError(f"seed {seed} retornou número inesperado de shots")
        per_seed[str(seed)] = counts
        aggregate.update(counts)
    if sum(aggregate.values()) != SHOTS_PER_SEED * len(NOISY_SEEDS):
        raise RuntimeError("agregação de shots incompleta")
    return dict(aggregate), per_seed


def write_circuit_artifacts(name: str, original, transpiled, manifest: dict[str, Any]) -> None:
    from qiskit import qpy
    from qiskit.qasm3 import dumps

    circuits = EXPERIMENT / "circuits"
    circuits.mkdir(parents=True, exist_ok=True)
    with (circuits / f"{name}.qpy").open("wb") as handle:
        qpy.dump(transpiled, handle)
    for suffix, circuit in (("original", original), ("transpiled", transpiled)):
        destination = circuits / f"{name}_{suffix}.qasm"
        try:
            destination.write_text(dumps(circuit), encoding="utf-8")
        except Exception as error:  # exportação é opcional, mas a falha fica auditável
            manifest.setdefault("qasm_export_failures", {})[name + "_" + suffix] = repr(error)


def package_versions() -> dict[str, str]:
    names = {distribution.metadata["Name"]: distribution.version for distribution in distributions()
             if distribution.metadata.get("Name")}
    return dict(sorted(names.items(), key=lambda item: item[0].lower()))


def git_value(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def preregistration_commit() -> str:
    commits = git_value("log", "--diff-filter=A", "--format=%H", "--", str(PREREG_PATH.relative_to(ROOT))).splitlines()
    if len(commits) != 1:
        raise RuntimeError("pré-registro deve ter exatamente um commit de criação")
    history = git_value("log", "--format=%H", "--", str(PREREG_PATH.relative_to(ROOT))).splitlines()
    if history != commits:
        raise RuntimeError("pré-registro não pode ter commits posteriores")
    return commits[0]


def sha256_sums() -> None:
    output = EXPERIMENT / "SHA256SUMS"
    rows = []
    for path in sorted(path for path in EXPERIMENT.rglob("*") if path.is_file() and path != output):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append(f"{digest}  {path.relative_to(EXPERIMENT).as_posix()}")
    output.write_text("\n".join(rows) + "\n", encoding="utf-8")


INSTANCES = (("F0", F0), ("F1", F1))
INVALIDATED_RUN = "invalidated-run-50294090960"
E8_FAILING_RUN = "50310050854"


def control_angles() -> list[tuple[float, float]]:
    """20 pares do controle pré-registrado (semente 7); o primeiro é confirmatório."""
    rng = random.Random(7)
    return [(rng.uniform(0, 2 * math.pi), rng.uniform(0, math.pi)) for _ in range(20)]


def optimal_state_indices(optima) -> np.ndarray:
    return np.array([sum(bit << index for index, bit in enumerate(x)) for x in optima])


def qiskit_bitstring(x: Sequence[int]) -> str:
    return "".join(str(bit) for bit in reversed(x))


def per_qubit_p1(counts: Mapping[str, int], n_variables: int) -> list[float]:
    total = sum(counts.values())
    ones = [0] * n_variables
    for bitstring, count in counts.items():
        for index, bit in enumerate(x_from_qiskit_bitstring(bitstring, n_variables)):
            ones[index] += count * bit
    return [value / total for value in ones]


def describe_counts(q: CVRPQubo, instance, minimum: float, optima, counts: Mapping[str, int]) -> dict[str, Any]:
    optimum_strings = {qiskit_bitstring(x) for x in optima}
    total = sum(counts.values())
    top = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:5]
    return {
        "metrics": evaluate_counts(q, instance, minimum, counts, optimum_strings),
        "top5": [{"bitstring": key, "count": value, "frequency": value / total,
                  "is_optimum": key in optimum_strings} for key, value in top],
        "p1_per_variable": per_qubit_p1(counts, q.n_variables),
    }


def total_variation_to_uniform(counts: Mapping[str, int], n_variables: int) -> float:
    total = sum(counts.values())
    size = 1 << n_variables
    seen = sum(abs(value / total - 1 / size) for value in counts.values())
    unseen = (size - len(counts)) / size
    return 0.5 * (seen + unseen)


def uniform_sampling_tv_baseline(n_variables: int, shots: int) -> float:
    """TV esperada só por amostragem finita de uma uniforme ideal (rng fixo, descritivo)."""
    draws = np.random.default_rng(12345).integers(0, 1 << n_variables, size=shots)
    counts = Counter(format(int(value), f"0{n_variables}b") for value in draws)
    return total_variation_to_uniform(counts, n_variables)


def run_noise_diagnostics(q, instance, minimum, optima, backend, layout, oracle_record, oracle_params, oracle_transpiled, h, j) -> dict[str, Any]:
    """D1, D2 e D3 no mesmo layout físico do circuito oracle (exploratório)."""
    from qiskit import QuantumCircuit, transpile
    from qiskit.quantum_info import Statevector

    n = q.n_variables
    n_shots = SHOTS_PER_SEED * len(NOISY_SEEDS)
    p0 = len(optima) / 2**n
    out: dict[str, Any] = {"physical_layout": list(layout), "shots": n_shots, "p0": p0}

    d1 = QuantumCircuit(n, n)
    d1.measure(range(n), range(n))
    t1 = transpile(d1, backend, initial_layout=list(layout), optimization_level=0, seed_transpiler=0)
    counts, _ = aggregate_noisy(backend, t1, n)
    out["D1_measure_only"] = {**describe_counts(q, instance, minimum, optima, counts), "cz": 0}

    d2 = QuantumCircuit(n, n)
    d2.h(range(n))
    d2.measure(range(n), range(n))
    t2 = transpile(d2, backend, initial_layout=list(layout), optimization_level=0, seed_transpiler=0)
    counts, _ = aggregate_noisy(backend, t2, n)
    out["D2_hadamard_uniform"] = {
        **describe_counts(q, instance, minimum, optima, counts), "cz": 0,
        "tv_distance_to_uniform": total_variation_to_uniform(counts, n),
        "tv_sampling_baseline_ideal_uniform": uniform_sampling_tv_baseline(n, n_shots),
    }

    # Circuito direto = o próprio circuito oracle já transpilado (mesmos portões e layout),
    # sem as medições finais. Nada é retranspilado nem otimizado depois do inverso.
    forward = oracle_transpiled.remove_final_measurements(inplace=False)
    forward_circuit = build_qaoa_circuit(n, h, j, oracle_params["gamma"], oracle_params["beta"], measure=False)
    retranspiled = transpile(forward_circuit, backend, initial_layout=list(layout), optimization_level=3,
                             seed_transpiler=oracle_record["seed"])
    inverse = forward.inverse()
    width = backend.num_qubits
    ideal = QuantumCircuit(width)
    ideal.compose(forward, qubits=range(width), inplace=True)
    ideal.barrier()
    ideal.compose(inverse, qubits=range(width), inplace=True)
    return_probability = float(abs(Statevector.from_instruction(ideal).data[0]) ** 2)
    if return_probability < 1 - 1e-9:
        raise RuntimeError(f"D3 ideal não retorna ao estado inicial: {return_probability}")
    composite = QuantumCircuit(width, n)
    composite.compose(ideal, qubits=range(width), inplace=True)
    composite.measure(list(layout), list(range(n)))
    cz_forward = int(forward.count_ops().get("cz", 0))
    cz_composite = int(composite.count_ops().get("cz", 0))
    if cz_composite != 2 * cz_forward:
        raise RuntimeError("D3: CZ do composto difere do dobro do circuito direto")
    counts, _ = aggregate_noisy(backend, composite, n)
    initial_state = "0" * n
    out["D3_qaoa_then_inverse"] = {
        **describe_counts(q, instance, minimum, optima, counts),
        "cz_forward": cz_forward, "cz_composite": cz_composite, "oracle_selected_cz": oracle_record["cz"],
        "forward_cz_equals_oracle_cz": cz_forward == oracle_record["cz"],
        "forward_source": "circuito oracle transpilado, sem medições finais",
        "cross_check_retranspile_with_fixed_layout_cz": int(retranspiled.count_ops().get("cz", 0)),
        "ideal_return_probability": return_probability,
        "noisy_probability_of_initial_state": counts.get(initial_state, 0) / sum(counts.values()),
        "transpile": {"optimization_level_forward": 3, "seed": oracle_record["seed"],
                      "composite_transpiled_again": False},
    }
    return out


def pv(value: float) -> str:
    return "< 1e-300 (abaixo do limite numérico)" if value == 0 else f"{value:.3g}"


def pct(value: float) -> str:
    return f"{100 * value:.2f}%"


def num(value: Any, digits: int = 4) -> str:
    return "n/d" if value is None else f"{value:.{digits}f}"


def build_report(prereg_sha: str, metrics: dict[str, Any], diagnostics: dict[str, Any], controls_table: dict[str, Any],
                 grids: dict[str, Any], sa: dict[str, Any]) -> str:
    lines: list[str] = []
    add = lines.append
    add("# IQM-01 — Algoritmo Quântico de Otimização Aproximada (QAOA) offline, rodada 2\n")
    add("## Objetivo e escopo\n")
    add("O IQM-01 verifica, apenas em simulação local, se o QUBO (Quadratic Unconstrained Binary Optimization, otimização binária quadrática sem restrições) validado no S04 pode alimentar QAOA de profundidade p=1 nas instâncias F0 e F1, e registra o veredito pré-registrado para a elegibilidade ao IQM-02 (primeira execução em QPU, Quantum Processing Unit). Usa só o perfil local `IQMFakeGarnet`. Não houve hardware, créditos, credenciais ou serviço quântico remoto. "
        f"O pré-registro (commit `{prereg_sha}`) não foi alterado nesta rodada.\n")
    add("## O que foi e não foi feito\n")
    add("Foram feitos: conversão QUBO→Ising, grade 64×64 de ângulos em vetor de estado sem ruído, transpilação com cinco sementes, simulação com ruído (3×4.000 medições por circuito), controle de ângulos aleatórios, baseline de simulated annealing (SA) interno, H1, H2, portão e diagnósticos de ruído D1 a D3. Não foram feitos: execução em QPU, IQM-01b, IQM-02, ajuste de penalidade ou novas instâncias.\n")
    add("## Desvio da execução\n")
    add(f"A execução anterior (run 50294090960) tinha um defeito em `noiseless_probabilities`: os índices eram `np.uint32`, e `1 - 2*bit` resultava em 4294967295 em vez de −1 quando o bit valia 1. As energias de Ising do simulador de vetor de estado ficaram erradas, e a seleção dos pares `oracle_P_opt` e `energy` foi feita sobre esse simulador. Correção: índices e `z` em `np.int64` (com verificação de tipo). "
        f"O teste E8 compara o simulador NumPy com o `Statevector` do Qiskit; ele falhou no código antigo (run {E8_FAILING_RUN}) e passa no corrigido. Os artefatos antigos foram preservados em `{INVALIDATED_RUN}/` (ver o `README.md` da pasta). Segundo desvio, descoberto durante a correção: `IQMFakeBackend.run` repassa só `shots` ao simulador e descarta `seed_simulator`, então as sementes de ruído pré-registradas (101, 202, 303) não eram aplicadas e as contagens com ruído da execução invalidada não são reproduzíveis por semente. Agora a simulação usa o mesmo `AerSimulator` com o modelo de ruído do `IQMFakeGarnet` e passa a semente (função `run_noisy`; teste E9 de reprodutibilidade). Isso torna efetivas as sementes pré-registradas e não as altera. Esta execução usa o mesmo `preregistration.json`; critérios, limiares, sementes, grade e família de hipóteses não mudaram.\n")
    add("## Aceite de engenharia (E1 a E8)\n")
    add("O workflow executa os testes antes do experimento, e o gerador só roda se `pytest` retornar sucesso. Portanto E1 (equivalência QUBO–Ising), E2 (decodificação e verificador nos ótimos), E3 (multiplicidade `m` e `p0`), E4 (ordem dos bits, inclusive após transpilação), E5 (estado uniforme com γ=β=0), E6 (busca estática de termos proibidos), E7 (guarda de sockets do Python) e E8 (simulador NumPy contra Qiskit, caso analítico e instâncias reais) passaram nesta execução, assim como E9 (sementes da simulação com ruído efetivas, teste adicional desta rodada). A guarda cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional (código nativo ou subprocessos podem contorná-lo).\n")
    add("## Registro científico\n")
    add("A seleção `oracle_P_opt` é uma calibração orientada por oráculo: usa o ótimo conhecido e não estaria disponível num problema real. H2 compara pipelines completos de execução (ângulos, transpilação, layout e ruído) e não isola o efeito dos ângulos. Alfa por teste: 0,0025.\n")
    add("| Instância | m | p0 | P(ótimo) sem ruído (oracle) | P(ótimo) com ruído (oracle) | H1 p-valor | H1 | H2 p-valor | H2 |")
    add("|---|--:|--:|--:|--:|--:|:--|--:|:--|")
    for label in ("F0", "F1"):
        g, m = grids[label], metrics[label]
        s = m["statistics"]
        add(f"| {label} | {g['m']} | {g['p0']:.6g} | {num(g['oracle_P_opt']['p_opt'])} | {num(m['oracle']['p_opt'])} | {pv(s['H1_p_value'])} | {'passa' if s['H1_pass'] else 'não passa'} | {pv(s['H2_p_value'])} | {'passa' if s['H2_pass'] else 'não passa'} |")
    add("")
    add("Pares escolhidos na grade (índices γ, β): " + "; ".join(
        f"{label}: oracle ({grids[label]['oracle_P_opt']['gamma_index']}, {grids[label]['oracle_P_opt']['beta_index']}), energy ({grids[label]['energy']['gamma_index']}, {grids[label]['energy']['beta_index']})"
        for label in ("F0", "F1")) + ".\n")
    for label in ("F0", "F1"):
        m = metrics[label]
        add(f"### Comparação oracle × energy × controle × SA — {label}\n")
        add("| Circuito | P(ótimo) | Wilson 95% | Viáveis | Gap médio (viáveis) | CZ | Prof. 2q | Prof. total |")
        add("|---|--:|:--|--:|--:|--:|--:|--:|")
        rows = [("oracle_P_opt", m["oracle"], m["pipeline_comparison"]["oracle"]),
                ("energy", m["energy"], m["pipeline_comparison"]["energy"]),
                ("controle confirmatório", m["control_confirmatory"], m["pipeline_comparison"]["control"])]
        for name, item, layout in rows:
            w = item["p_opt_wilson_95"]
            add(f"| {name} | {num(item['p_opt'])} | [{w[0]:.4f}, {w[1]:.4f}] | {pct(item['feasible_rate'])} | {num(item['mean_optimality_gap_feasible'])} | {layout['cz']} | {layout['two_qubit_depth']} | {layout['depth']} |")
        sm = sa[label]["metrics"]
        w = sm["p_opt_wilson_95"]
        add(f"| SA interno (12.000 leituras) | {num(sm['p_opt'])} | [{w[0]:.4f}, {w[1]:.4f}] | {pct(sm['feasible_rate'])} | {num(sm['mean_optimality_gap_feasible'])} | n/a | n/a | n/a |")
        add("")
    add("## Limitação do modelo de ruído\n")
    add("### Achado: a métrica decodificada e a referência p0 não medem a mesma coisa\n")
    add("O `P(ótimo)` pré-registrado das medições conta qualquer bitstring que `decode_strict` e o verificador aceitam com o custo ótimo. `decode_strict` lê somente as variáveis `x` e ignora as de ocupação `u`; assim, várias configurações de N bits decodificam para a mesma rota ótima. A referência `p0 = m / 2^N` conta a configuração exata de N bits que minimiza o QUBO, a mesma noção usada na grade sem ruído. Por isso uma distribuição uniforme, sem nenhuma informação do problema, já tem `P(ótimo)` decodificado maior que `p0`. Nada disto altera H1, H2 ou o portão, que seguem a regra pré-registrada; são métricas exploratórias adicionais (pós-hoc, não confirmatórias).\n")
    add("| Instância | N | p0 (configuração exata) | Uniforme sob a métrica decodificada | Razão | D2 decodificada | D2 configuração exata |")
    add("|---|--:|--:|--:|--:|--:|--:|")
    for label in ("F0", "F1"):
        g, d = grids[label], diagnostics[label]
        ref = g["uniform_decoded_reference"]["fraction"]
        d2 = d["D2_hadamard_uniform"]["metrics"]
        add(f"| {label} | {g['n_variables']} | {g['p0']:.6g} | {ref:.6g} ({g['uniform_decoded_reference']['configs_decoding_to_optimum']} de {2 ** g['n_variables']}) | {ref / g['p0']:.1f}× | {num(d2['p_opt'], 5)} | {num(d2['p_exact_opt'], 5)} |")
    add("")
    add("### Diagnósticos D1, D2 e D3 (exploratórios, descritivos)\n")
    add("Mesmo layout físico do circuito oracle de cada instância, 12.000 medições por circuito, sem teste confirmatório.\n")
    add("| Instância | Circuito | P(ótimo) decodificada | P(configuração exata) | p0 | 5 bitstrings mais frequentes (frequência) |")
    add("|---|---|--:|--:|--:|---|")
    for label in ("F0", "F1"):
        d = diagnostics[label]
        for key, name in (("D1_measure_only", "D1 só medição"), ("D2_hadamard_uniform", "D2 Hadamard"), ("D3_qaoa_then_inverse", "D3 QAOA + inverso")):
            item = d[key]
            top = ", ".join(f"{t['bitstring']}{'*' if t['is_optimum'] else ''} ({t['frequency']:.3f})" for t in item["top5"])
            add(f"| {label} | {name} | {num(item['metrics']['p_opt'], 5)} | {num(item['metrics']['p_exact_opt'], 5)} | {d['p0']:.6g} | {top} |")
    add("\n`*` marca o bitstring ótimo (convenção Qiskit, qubit 0 à direita).\n")
    for label in ("F0", "F1"):
        d = diagnostics[label]
        d3 = d["D3_qaoa_then_inverse"]
        add(f"**{label}.** Probabilidade de ler 1 por variável (índice 0 a N−1). "
            f"D1: {[round(v, 3) for v in d['D1_measure_only']['p1_per_variable']]}. "
            f"D2: {[round(v, 3) for v in d['D2_hadamard_uniform']['p1_per_variable']]}. "
            f"D3: {[round(v, 3) for v in d3['p1_per_variable']]}. "
            f"Distância de variação total de D2 até a uniforme: {d['D2_hadamard_uniform']['tv_distance_to_uniform']:.4f} (referência só por amostragem finita de uma uniforme ideal: {d['D2_hadamard_uniform']['tv_sampling_baseline_ideal_uniform']:.4f}). "
            f"D3: o circuito direto é o circuito oracle selecionado sem as medições finais ({d3['cz_forward']} CZ; CZ do oracle selecionado: {d3['oracle_selected_cz']}); o composto tem {d3['cz_composite']} CZ, o dobro, e não foi retranspilado (retranspilar com layout fixo daria {d3['cross_check_retranspile_with_fixed_layout_cz']} CZ, só como conferência). "
            f"Probabilidade ideal de retorno ao estado inicial: {d3['ideal_return_probability']:.12f}. Fração com ruído que lê o estado inicial: {d3['noisy_probability_of_initial_state']:.4f}.\n")
    add("### Controles: P(ótimo) sem e com ruído\n")
    add("A coluna sem ruído vem do vetor de estado corrigido e conta a configuração exata. As duas colunas com ruído vêm da simulação no `IQMFakeGarnet`: configuração exata (comparável à coluna sem ruído) e decodificada (a métrica pré-registrada).\n")
    for label in ("F0", "F1"):
        t = controls_table[label]
        add(f"**{label}** (20 pares sorteados, semente 7): média sem ruído {t['mean_noiseless']:.4f}; com ruído, configuração exata {t['mean_noisy_exact']:.4f} e decodificada {t['mean_noisy']:.4f}. "
            f"O ruído elevou P(configuração exata) em {t['n_noisy_exact_greater']} de 20 pares. A P decodificada superou a P sem ruído em {t['n_noisy_greater']} de 20 pares, mas essa comparação mistura métricas diferentes. "
            f"{t['n_pass_noisy_ratio']} de 20 controles passam o critério `noisy_ratio` (P decodificada ≥ 2·p0).\n")
        add("| Par | γ | β | Sem ruído (exata) | Com ruído (exata) | Com ruído (decodificada) |")
        add("|---|--:|--:|--:|--:|--:|")
        for row in t["rows"]:
            add(f"| {row['name']} | {row['gamma']:.4f} | {row['beta']:.4f} | {num(row['p_opt_noiseless'], 5)} | {num(row['p_exact_opt_noisy'], 5)} | {num(row['p_opt_noisy'], 5)} |")
        add("")
    add("### Análise exploratória pós-hoc por configuração exata (não confirmatória)\n")
    add("Não substitui H1 nem H2. Usa a configuração exata de N bits, coerente com `p0`, sobre as mesmas 12.000 medições.\n")
    add("| Instância | P exata oracle | P exata controle | Binomial vs p0 (p-valor) | Fisher oracle > controle (p-valor) |")
    add("|---|--:|--:|--:|--:|")
    for label in ("F0", "F1"):
        e = metrics[label]["exploratory_post_hoc_exact_configuration"]
        add(f"| {label} | {num(e['oracle_p_exact_opt'], 5)} | {num(e['control_p_exact_opt'], 5)} | {pv(e['binomial_vs_p0_p_value'])} | {pv(e['fisher_oracle_vs_control_p_value'])} |")
    add("")
    add("### Atribuição descritiva (sem inferência causal forte)\n")
    non_discriminating = []
    for label in ("F0", "F1"):
        d, t, g, m = diagnostics[label], controls_table[label], grids[label], metrics[label]
        e = m["exploratory_post_hoc_exact_configuration"]
        ratio = e["uniform_decoded_over_p0"]
        if ratio >= 2:
            non_discriminating.append(label)
        d1, d2, d3 = (d[k]["metrics"] for k in ("D1_measure_only", "D2_hadamard_uniform", "D3_qaoa_then_inverse"))
        add(f"**{label}.** (a) Ângulos: sem ruído, `oracle_P_opt` dá P(configuração exata) {num(g['oracle_P_opt']['p_opt'])} contra média {t['mean_noiseless']:.4f} dos 20 controles; com ruído, P decodificada {num(m['oracle']['p_opt'])} (exata {num(m['oracle']['p_exact_opt'])}) contra {num(m['control_confirmatory']['p_opt'])} (exata {num(m['control_confirmatory']['p_exact_opt'])}) do controle confirmatório. "
            f"(b) Transpilação e layout: o pipeline oracle usa {m['pipeline_comparison']['oracle']['cz']} CZ e o do controle confirmatório {m['pipeline_comparison']['control']['cz']} CZ; como o layout é escolhido por circuito, essa diferença entra em H2. "
            f"(c) Modelo de ruído e métrica: um circuito sem informação do problema (D2) tem P decodificada {num(d2['p_opt'], 5)} (exata {num(d2['p_exact_opt'], 5)}; p0 = {d['p0']:.6g}); só medição (D1), {num(d1['p_opt'], 5)} (exata {num(d1['p_exact_opt'], 5)}); QAOA seguido do inverso (D3), {num(d3['p_opt'], 5)} (exata {num(d3['p_exact_opt'], 5)}). "
            f"A uniforme ideal sob a métrica decodificada já valeria {e['p_uniform_decoded_reference']:.6g}, {ratio:.1f}× p0. Estes números descrevem associações e não isolam causas; as assimetrias de leitura do perfil de ruído são uma explicação possível para o desvio de D1 e D3, não demonstrada aqui.\n")
    if non_discriminating:
        ratios = ", ".join(
            f"{label} {metrics[label]['exploratory_post_hoc_exact_configuration']['uniform_decoded_over_p0']:.1f}×"
            for label in non_discriminating)
        names = ", ".join(non_discriminating)
        add(f"**Declaração.** Em {names}, H1 e o critério `noisy_ratio` do portão não são discriminantes neste modelo: uma distribuição uniforme, sem informação do problema, já satisfaz `P(ótimo) decodificada ≥ 2·p0` (razão {ratios}). Parte do aumento aparente de P(ótimo) com ruído vem de comparar a métrica decodificada (medições) com a configuração exata (vetor de estado). H2 compara duas medições com a mesma métrica e é o teste informativo.\n")
    else:
        add("**Declaração.** A uniforme não satisfaz o critério `noisy_ratio` em nenhuma instância; H1 e `noisy_ratio` não foram marcados como não discriminantes.\n")
    gate = metrics["gate_to_IQM02"]
    add("## Registros separados do portão\n")
    add("**(a) Veredito mecânico do portão (regra pré-registrada, sem alteração).** "
        + "; ".join(f"{label}: CZ {('passa' if metrics[label]['gate']['cz_screening'] else 'não passa')}, `noisy_ratio` {('passa' if metrics[label]['gate']['noisy_ratio'] else 'não passa')}" for label in ("F0", "F1"))
        + f". Elegibilidade: F0 = {gate['F0']}, F1 = {gate['F1']}. O portão é uma heurística conservadora de triagem, não uma estimativa de fidelidade.\n")
    add("**(b) Interpretação científica da capacidade discriminante do portão.** "
        + (f"Em {', '.join(non_discriminating)}, o critério `noisy_ratio` é satisfeito por uma distribuição uniforme (ver Declaração), logo o veredito mecânico não distingue um benefício do QAOA de um artefato da métrica. " if non_discriminating else "Nos diagnósticos acima, a uniforme não satisfez o critério `noisy_ratio`. ")
        + "O filtro de CZ (`0,994^n_cz ≥ 0,30`) depende só da contagem de portas e não mede qualidade da solução. H2, que compara pipelines completos com a mesma métrica, é o único teste confirmatório que contrasta o QAOA com um controle; seu resultado está na tabela de H1/H2.\n")
    add("**(c) Recomendação sobre hardware.** Permanece bloqueado até nova deliberação do fundador, independentemente de (a).\n")
    add("## Limites e o que este resultado não autoriza\n")
    add("A seleção confirmatória usa o ótimo conhecido (oráculo). As instâncias são mínimas (6 e 12 qubits lógicos), com p=1 e um único modelo de ruído simulado. Este resultado não autoriza execução em hardware, mudança de TRL (Technology Readiness Level) nem alegação de vantagem quântica.\n")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=EXPERIMENT)
    args = parser.parse_args()
    if args.out.resolve() != EXPERIMENT.resolve():
        raise ValueError("IQM-01 grava apenas no diretório de artefatos pré-registrado")
    from iqm.qiskit_iqm import IQMFakeGarnet

    backend = IQMFakeGarnet()
    head_sha = os.environ.get("GITHUB_HEAD_SHA") or git_value("rev-parse", "HEAD")
    executed_sha = git_value("rev-parse", "HEAD")
    prereg_sha = preregistration_commit()
    manifest: dict[str, Any] = {
        "experiment_id": "IQM-01",
        "round": 2,
        "preregistration_creation_commit": prereg_sha,
        "generator_commit": head_sha,
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "github_event_name": os.environ.get("GITHUB_EVENT_NAME"),
        "head_sha": head_sha,
        "executed_sha": executed_sha,
        "executed_sha_is_synthetic_merge": bool(os.environ.get("GITHUB_EVENT_NAME") == "pull_request"),
        "python": platform.python_version(),
        "dependencies": package_versions(),
        "backend": {"name": backend.name, "type": "IQMFakeGarnet", "local_simulation": True},
        "seeds": {"layout": list(LAYOUT_SEEDS), "noisy": list(NOISY_SEEDS), "control_rng": 7,
                  "noisy_seed_effective": True},
        "invalidated_run": {"run_id": "50294090960", "folder": INVALIDATED_RUN,
                            "reason": "estouro uint32 em noiseless_probabilities"},
        "credits_consumed": 0,
        "hardware_access": False,
        "python_socket_guard_active": True,
        "network_guard_limit": "O bloqueio cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional (código nativo ou subprocessos podem contorná-lo).",
        "instances": {},
    }
    results_dir = EXPERIMENT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    grid_output: dict[str, Any] = {}
    noisy_output: dict[str, Any] = {}
    control_output: dict[str, Any] = {}
    metrics_output: dict[str, Any] = {}
    sa_output: dict[str, Any] = {}
    diagnostics_output: dict[str, Any] = {}
    controls_table: dict[str, Any] = {}

    controls = control_angles()
    for label, instance in INSTANCES:
        q = build_cvrp_qubo(instance, capacity_mode=CAPACITY_NONE)
        minimum, optima = enumerate_optima(q)
        exact = solve_exact(instance)
        if exact.optimal_cost is None or abs(exact.optimal_cost - minimum) > 1e-9:
            raise RuntimeError(f"{label}: QUBO e referência exata divergem")
        h_raw, j_raw, const, variables = qubo_to_ising(q)
        h, j, normalization = normalize_ising(h_raw, j_raw)
        rows, oracle, energy = select_grid_parameters(q, h, j, optima)
        grid_output[label] = {
            "n_variables": q.n_variables, "quadratic_terms": q.n_quadratic_terms,
            "optimum": minimum, "m": len(optima), "p0": len(optima) / 2**q.n_variables,
            "ising_constant_unnormalized": const, "ising_normalization": normalization,
            "variable_order": variables, "oracle_P_opt": oracle, "energy": energy, "grid": rows,
        }
        optimal_indices = optimal_state_indices(optima)
        opt_strings = {qiskit_bitstring(x) for x in optima}
        decoded_reference = decoded_uniform_reference(q, instance, minimum)
        grid_output[label]["uniform_decoded_reference"] = decoded_reference
        candidates = [("oracle", oracle), ("energy", energy)] + [
            ("control" if index == 0 else f"control_exploratory_{index}", {"gamma": gamma, "beta": beta})
            for index, (gamma, beta) in enumerate(controls)
        ]
        records: dict[str, Any] = {}
        for circuit_name, parameters in candidates:
            original = build_qaoa_circuit(q.n_variables, h, j, parameters["gamma"], parameters["beta"], measure=True)
            transpiled, selected_layout, all_layouts = transpile_selected(original, backend)
            counts, per_seed = aggregate_noisy(backend, transpiled, q.n_variables)
            noiseless = noiseless_probabilities(q.n_variables, h, j, parameters["gamma"], parameters["beta"])
            records[circuit_name] = {
                "parameters": {"gamma": parameters["gamma"], "beta": parameters["beta"]},
                "p_opt_noiseless": float(noiseless[optimal_indices].sum()),
                "layout_candidates": all_layouts,
                "selected_layout": selected_layout,
                "counts_per_seed": per_seed,
                "metrics": evaluate_counts(q, instance, minimum, counts, opt_strings),
            }
            if circuit_name in {"oracle", "energy", "control"}:
                write_circuit_artifacts(f"{label}_{circuit_name}", original, transpiled, manifest)
            if circuit_name == "oracle":
                oracle_layout = list(selected_layout["physical_qubits"])
                oracle_transpiled = transpiled
        oracle_metrics = records["oracle"]["metrics"]
        control_metrics = records["control"]["metrics"]
        p0 = len(optima) / 2**q.n_variables
        h1 = binomial_sf(oracle_metrics["optimal_count"], oracle_metrics["shots"], p0)
        h2 = fisher_one_sided(oracle_metrics["optimal_count"], control_metrics["optimal_count"], oracle_metrics["shots"])
        gate_cz = 0.994 ** records["oracle"]["selected_layout"]["cz"] >= 0.30
        gate_ratio = oracle_metrics["p_opt"] >= 2 * p0
        metrics_output[label] = {
            "oracle": oracle_metrics, "energy": records["energy"]["metrics"],
            "control_confirmatory": control_metrics,
            "controls_exploratory": {key: value["metrics"] for key, value in records.items() if key.startswith("control_exploratory_")},
            "statistics": {"alpha_per_test": 0.0025, "H1_p_value": h1, "H1_pass": h1 < 0.0025,
                           "H2_p_value": h2, "H2_pass": h2 < 0.0025},
            "gate": {"cz_screening": gate_cz, "noisy_ratio": gate_ratio, "eligible_local": gate_cz and gate_ratio},
            "exploratory_post_hoc_exact_configuration": {
                "note": "pós-hoc, exploratório, NÃO confirmatório; não altera H1, H2 nem o portão",
                "p0_exact": p0,
                "p_uniform_decoded_reference": decoded_reference["fraction"],
                "uniform_decoded_over_p0": decoded_reference["fraction"] / p0,
                "oracle_p_exact_opt": oracle_metrics["p_exact_opt"],
                "control_p_exact_opt": control_metrics["p_exact_opt"],
                "binomial_vs_p0_p_value": binomial_sf(oracle_metrics["exact_optimal_count"], oracle_metrics["shots"], p0),
                "fisher_oracle_vs_control_p_value": fisher_one_sided(
                    oracle_metrics["exact_optimal_count"], control_metrics["exact_optimal_count"], oracle_metrics["shots"]),
            },
            "pipeline_comparison": {key: {"cz": value["selected_layout"]["cz"],
                                             "two_qubit_depth": value["selected_layout"]["two_qubit_depth"],
                                             "depth": value["selected_layout"]["depth"]}
                                    for key, value in records.items() if key in {"oracle", "energy", "control"}},
        }
        noisy_output[label] = {key: value for key, value in records.items() if key in {"oracle", "energy"}}
        control_output[label] = {key: value for key, value in records.items() if key.startswith("control")}

        control_rows = [{"name": "oracle_P_opt" if key == "oracle" else "energy" if key == "energy" else
                         ("controle confirmatório" if key == "control" else key.replace("control_exploratory_", "exploratório ")),
                         "key": key, "gamma": value["parameters"]["gamma"], "beta": value["parameters"]["beta"],
                         "p_opt_noiseless": value["p_opt_noiseless"], "p_opt_noisy": value["metrics"]["p_opt"],
                         "p_exact_opt_noisy": value["metrics"]["p_exact_opt"],
                         "noisy_wilson_95": value["metrics"]["p_opt_wilson_95"]}
                        for key, value in records.items()]
        twenty = [row for row in control_rows if row["key"].startswith("control")]
        controls_table[label] = {
            "rows": twenty + [row for row in control_rows if row["key"] in {"oracle", "energy"}],
            "mean_noiseless": sum(r["p_opt_noiseless"] for r in twenty) / len(twenty),
            "mean_noisy": sum(r["p_opt_noisy"] for r in twenty) / len(twenty),
            "mean_noisy_exact": sum(r["p_exact_opt_noisy"] for r in twenty) / len(twenty),
            "n_noisy_greater": sum(r["p_opt_noisy"] > r["p_opt_noiseless"] for r in twenty),
            "n_noisy_exact_greater": sum(r["p_exact_opt_noisy"] > r["p_opt_noiseless"] for r in twenty),
            "n_pass_noisy_ratio": sum(r["p_opt_noisy"] >= 2 * p0 for r in twenty),
        }
        diagnostics_output[label] = run_noise_diagnostics(
            q, instance, minimum, optima, backend, oracle_layout, records["oracle"]["selected_layout"],
            records["oracle"]["parameters"], oracle_transpiled, h, j)
        diagnostics_output[label]["controls"] = controls_table[label]

        samples = sample_qubo(q, sampler="internal", num_reads=12000, seed=0)
        sa_counts: Counter[str] = Counter()
        for sample in samples:
            sa_counts[qiskit_bitstring(sample.x)] += 1
        sa_output[label] = {"sampler": "internal", "num_reads": 12000, "num_sweeps": 300, "seed": 0,
                            "counts": dict(sa_counts), "metrics": evaluate_counts(q, instance, minimum, sa_counts, opt_strings)}
        manifest["instances"][label] = {"instance_id": instance.instance_id, "m": len(optima), "p0": p0,
                                           "n_variables": q.n_variables, "quadratic_terms": q.n_quadratic_terms,
                                           "optimum": minimum, "physical_layout_oracle": oracle_layout,
                                           "uniform_decoded_reference": decoded_reference}

    gate_f0 = metrics_output["F0"]["gate"]["eligible_local"]
    metrics_output["gate_to_IQM02"] = {
        "F0": gate_f0,
        "F1": bool(gate_f0 and "F1" in metrics_output and metrics_output["F1"]["gate"]["eligible_local"]),
    }
    outputs = {"statevector_grid.json": grid_output, "noisy_counts.json": noisy_output,
               "control_counts.json": control_output, "sa_baseline.json": sa_output,
               "metrics.json": metrics_output, "noise_diagnostics.json": diagnostics_output}
    for name, payload in outputs.items():
        (results_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    manifest["metrics"] = metrics_output
    manifest["gate_to_IQM02"] = metrics_output["gate_to_IQM02"]
    manifest["diagnostics_file"] = "results/noise_diagnostics.json"
    (EXPERIMENT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    report = build_report(prereg_sha, metrics_output, diagnostics_output, controls_table, grid_output, sa_output)
    (EXPERIMENT / "REPORT.md").write_text(report, encoding="utf-8")
    sha256_sums()


if __name__ == "__main__":
    main()
