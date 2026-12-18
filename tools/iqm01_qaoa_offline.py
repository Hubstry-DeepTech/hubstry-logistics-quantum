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
    """Vetor de estado p=1, calculado localmente para a grade completa."""
    indices = np.arange(1 << n_variables, dtype=np.uint32)
    z = np.array([1 - 2 * ((indices >> index) & 1) for index in range(n_variables)])
    energy = sum(value * z[index] for index, value in h.items())
    energy = energy.astype(float, copy=False)
    for (left, right), value in j.items():
        energy += value * z[left] * z[right]
    state = np.exp(-1j * gamma * energy) / math.sqrt(1 << n_variables)
    cos_beta, sin_beta = math.cos(beta), -1j * math.sin(beta)
    for qubit in range(n_variables):
        block = 1 << qubit
        period = block << 1
        mixed = state.copy()
        for start in range(0, len(state), period):
            zero = slice(start, start + block)
            one = slice(start + block, start + period)
            state_zero, state_one = state[zero], state[one]
            mixed[zero] = cos_beta * state_zero + sin_beta * state_one
            mixed[one] = sin_beta * state_zero + cos_beta * state_one
        state = mixed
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


def evaluate_counts(q: CVRPQubo, instance, optimum: float, counts: Mapping[str, int]) -> dict[str, Any]:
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
    return {
        "shots": total,
        "optimal_count": optimal,
        "p_opt": optimal / total if total else 0.0,
        "p_opt_wilson_95": wilson_interval(optimal, total),
        "feasible_count": feasible,
        "feasible_rate": feasible / total if total else 0.0,
        "mean_qubo_energy": weighted_energy / total if total else None,
        "mean_optimality_gap_feasible": weighted_gap / feasible if feasible else None,
    }


def aggregate_noisy(backend, circuit, n_variables: int) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    aggregate: Counter[str] = Counter()
    per_seed: dict[str, dict[str, int]] = {}
    for seed in NOISY_SEEDS:
        result = backend.run(circuit, shots=SHOTS_PER_SEED, seed_simulator=seed).result()
        counts = {str(key): int(value) for key, value in result.get_counts().items()}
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=EXPERIMENT)
    args = parser.parse_args()
    if args.out.resolve() != EXPERIMENT.resolve():
        raise ValueError("IQM-01 grava apenas no diretório de artefatos pré-registrado")
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    from iqm.qiskit_iqm import IQMFakeGarnet

    backend = IQMFakeGarnet()
    head_sha = os.environ.get("GITHUB_HEAD_SHA") or git_value("rev-parse", "HEAD")
    executed_sha = git_value("rev-parse", "HEAD")
    manifest: dict[str, Any] = {
        "experiment_id": "IQM-01",
        "preregistration_creation_commit": preregistration_commit(),
        "generator_commit": head_sha,
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "head_sha": head_sha,
        "executed_sha": executed_sha,
        "executed_sha_is_synthetic_merge": bool(os.environ.get("GITHUB_EVENT_NAME") == "pull_request"),
        "python": platform.python_version(),
        "dependencies": package_versions(),
        "backend": {"name": backend.name, "type": "IQMFakeGarnet", "local_simulation": True},
        "seeds": {"layout": list(LAYOUT_SEEDS), "noisy": list(NOISY_SEEDS), "control_rng": 7},
        "credits_consumed": 0,
        "hardware_access": False,
        "python_socket_guard_active": True,
        "network_guard_limit": "O bloqueio cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional (código nativo ou subprocessos podem contorná-lo).",
        "instances": {},
    }
    (EXPERIMENT / "results").mkdir(parents=True, exist_ok=True)
    grid_output: dict[str, Any] = {}
    noisy_output: dict[str, Any] = {}
    control_output: dict[str, Any] = {}
    metrics_output: dict[str, Any] = {}
    sa_output: dict[str, Any] = {}

    control_rng = random.Random(7)
    controls = [(control_rng.uniform(0, 2 * math.pi), control_rng.uniform(0, math.pi)) for _ in range(20)]
    for label, instance in (("F0", F0), ("F1", F1)):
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
        candidates = [("oracle", oracle), ("energy", energy)] + [
            ("control" if index == 0 else f"control_exploratory_{index}", {"gamma": gamma, "beta": beta})
            for index, (gamma, beta) in enumerate(controls)
        ]
        records: dict[str, Any] = {}
        for circuit_name, parameters in candidates:
            original = build_qaoa_circuit(q.n_variables, h, j, parameters["gamma"], parameters["beta"], measure=True)
            transpiled, selected_layout, all_layouts = transpile_selected(original, backend)
            counts, per_seed = aggregate_noisy(backend, transpiled, q.n_variables)
            records[circuit_name] = {
                "parameters": {"gamma": parameters["gamma"], "beta": parameters["beta"]},
                "layout_candidates": all_layouts,
                "selected_layout": selected_layout,
                "counts_per_seed": per_seed,
                "metrics": evaluate_counts(q, instance, minimum, counts),
            }
            if circuit_name in {"oracle", "energy", "control"}:
                write_circuit_artifacts(f"{label}_{circuit_name}", original, transpiled, manifest)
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
            "pipeline_comparison": {key: {"cz": value["selected_layout"]["cz"],
                                             "two_qubit_depth": value["selected_layout"]["two_qubit_depth"],
                                             "depth": value["selected_layout"]["depth"]}
                                    for key, value in records.items() if key in {"oracle", "energy", "control"}},
        }
        noisy_output[label] = {key: value for key, value in records.items() if key in {"oracle", "energy"}}
        control_output[label] = {key: value for key, value in records.items() if key.startswith("control")}
        samples = sample_qubo(q, sampler="internal", num_reads=12000, seed=0)
        sa_counts: Counter[str] = Counter()
        for sample in samples:
            bitstring = "".join(str(bit) for bit in reversed(sample.x))
            sa_counts[bitstring] += 1
        sa_output[label] = {"sampler": "internal", "num_reads": 12000, "num_sweeps": 300, "seed": 0,
                            "counts": dict(sa_counts), "metrics": evaluate_counts(q, instance, minimum, sa_counts)}
        manifest["instances"][label] = {"instance_id": instance.instance_id, "m": len(optima), "p0": p0,
                                           "n_variables": q.n_variables, "quadratic_terms": q.n_quadratic_terms,
                                           "optimum": minimum}

    metrics_output["gate_to_IQM02"] = {
        "F0": metrics_output["F0"]["gate"]["eligible_local"],
        "F1": bool(metrics_output["F0"]["gate"]["eligible_local"] and metrics_output["F1"]["gate"]["eligible_local"]),
    }
    (EXPERIMENT / "results" / "statevector_grid.json").write_text(json.dumps(grid_output, indent=2) + "\n", encoding="utf-8")
    (EXPERIMENT / "results" / "noisy_counts.json").write_text(json.dumps(noisy_output, indent=2) + "\n", encoding="utf-8")
    (EXPERIMENT / "results" / "control_counts.json").write_text(json.dumps(control_output, indent=2) + "\n", encoding="utf-8")
    (EXPERIMENT / "results" / "sa_baseline.json").write_text(json.dumps(sa_output, indent=2) + "\n", encoding="utf-8")
    (EXPERIMENT / "results" / "metrics.json").write_text(json.dumps(metrics_output, indent=2) + "\n", encoding="utf-8")
    manifest["metrics"] = metrics_output
    manifest["gate_to_IQM02"] = metrics_output["gate_to_IQM02"]
    (EXPERIMENT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    report = """# IQM-01 — Algoritmo Quântico de Otimização Aproximada (QAOA) offline

## Objetivo e escopo

O IQM-01 verificou em simulação local se o QUBO (Quadratic Unconstrained Binary Optimization, otimização binária quadrática sem restrições) validado no S04 pode alimentar QAOA de profundidade p=1 nas instâncias F0 e F1. Foram usados somente o perfil local `IQMFakeGarnet`, transpilaçao local e simulação com ruído. Não houve unidade de processamento quântico (QPU), hardware, créditos, credenciais ou serviço quântico remoto.

## Aceite de engenharia

A integração contínua (CI) executa E1 a E7 antes deste gerador. Como este relatório só é criado após `pytest` retornar sucesso, E1 (equivalência QUBO–Ising), E2 (decodificação e verificador), E3 (multiplicidade e referência uniforme), E4 (ordem dos bits), E5 (estado uniforme), E6 (detector estático) e E7 (guarda de sockets Python) foram aprovados nesta execução. O guarda cobre conexões feitas pelo Python, não é isolamento integral de rede no sistema operacional (código nativo ou subprocessos podem contorná-lo).

## Registro científico pré-registrado

A seleção confirmatória `oracle_P_opt` maximiza a probabilidade do ótimo na grade sem ruído. É uma calibração orientada por oráculo: usa o ótimo conhecido e não estaria disponível em um problema real. O par `energy` minimiza a energia esperada sem usar o ótimo. H1 aplica binomial exato unilateral contra `p0`; H2 aplica Fisher exato unilateral contra o controle confirmatório, ambos com α=0,0025. Os controles exploratórios e `energy` recebem somente descrição e intervalos de Wilson.

H2 compara pipelines completos de execução, isto é, ângulos, transpilaçao, layout e ruído. Ela não isola nem atribui causalidade apenas aos ângulos. Os CZ e as profundidades dos pipelines comparados aparecem em `metrics.json`.

## Métricas, hipóteses e portão

```json
""" + json.dumps(metrics_output, indent=2) + """
```

O portão para IQM-02 é uma heurística conservadora de triagem, não uma estimativa de fidelidade. Resultado negativo de H1, H2 ou do portão permanece um resultado científico válido e não reprova o aceite de engenharia.

## Limites

Este resultado não autoriza execução em hardware, mudança de Technology Readiness Level (TRL, nível de maturidade tecnológica) nem alegação de vantagem quântica. O baseline clássico é o simulated annealing interno pré-registrado, não uma comparação de desempenho geral.
"""
    (EXPERIMENT / "REPORT.md").write_text(report, encoding="utf-8")
    sha256_sums()


if __name__ == "__main__":
    main()
