"""
Validacao por enumeracao completa do QUBO CVRP (S04). Requer numpy.

Para uma instancia pequena (N <= MAX_VARIABLES variaveis binarias) enumera TODAS
as 2^N configuracoes e verifica, sem amostragem e sem reparo:

  E1  conjunto viavel: as configuracoes "consistentes" (todas as penalidades
      nulas, identificadas com o QUBO so de penalidades; nao depende do valor da
      penalidade) decodificam, via decodificador estrito + verificador
      independente, exatamente no conjunto de TODAS as solucoes viaveis da
      referencia exata, e sua energia e igual ao custo da solucao;
  E2  minimos globais: o conjunto de solucoes nos minimos globais do QUBO e
      igual ao conjunto de otimos do modelo exato, e a energia minima e igual
      ao custo otimo;
  E3  separacao estrita: min E(inviavel) > min E(viavel); empate e FALHA.
      "Viavel" = decodificador estrito aceita E o verificador independente aceita;
      "inviavel" = qualquer outra configuracao.

Todos os desvios sao registrados em ``counterexamples``. Nada e reparado.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

from data_layer.instance import ProblemInstance

from .exact_cvrp import Solution, solve_exact
from .qubo_cvrp import CVRPQubo, build_cvrp_qubo, decode_strict
from .verifier import verify_solution

MAX_VARIABLES = 24
_TOL = 1e-9


@dataclass
class EquivalenceReport:
    instance_id: str
    n_variables: int
    n_quadratic_terms: int
    penalty: float
    n_configurations: int
    exact_optimal_cost: Optional[float]
    exact_n_feasible: int
    exact_n_optimal: int
    qubo_min_energy: float
    n_global_minima_configs: int
    n_global_minima_solutions: int
    n_configs_consistent: int
    n_feasible_solutions_found_in_qubo: int
    min_energy_viable: Optional[float]
    min_energy_inviable: Optional[float]
    separation_margin: Optional[float]
    min_viable_verdict: str = ""
    min_inviable_verdict: str = ""
    e1_feasible_set_equal: bool = False
    e1_energy_equals_cost: bool = False
    e2_minima_equal_optima: bool = False
    e3_strict_separation: bool = False
    counterexamples: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return (
            self.e1_feasible_set_equal
            and self.e1_energy_equals_cost
            and self.e2_minima_equal_optima
            and self.e3_strict_separation
        )


def _energies(q: CVRPQubo):
    import numpy as np

    n = q.n_variables
    if n > MAX_VARIABLES:
        raise ValueError(f"enumeracao limitada a {MAX_VARIABLES} variaveis (N={n})")
    m = np.zeros((n, n), dtype=np.float64)
    for i, c in q.linear.items():
        m[i, i] += c
    for (i, j), c in q.quadratic.items():
        m[i, j] += c
    total = 1 << n
    out = np.empty(total, dtype=np.float64)
    shifts = np.arange(n, dtype=np.uint32)
    chunk = 1 << 16
    for start in range(0, total, chunk):
        idx = np.arange(start, min(start + chunk, total), dtype=np.uint32)
        bits = ((idx[:, None] >> shifts) & 1).astype(np.float64)
        out[start:start + len(idx)] = q.offset + np.einsum("ij,ij->i", bits @ m, bits)
    return out


def _bits(code: int, n: int) -> List[int]:
    return [(code >> k) & 1 for k in range(n)]


def _classify(inst: ProblemInstance, q: CVRPQubo, code: int):
    """(viavel?, solucao canonica ou None, veredito textual)."""
    x = _bits(code, q.n_variables)
    dec = decode_strict(q, x)
    if dec.routes is None:
        return False, None, "decodificador rejeitou: " + "; ".join(dec.defects)
    ver = verify_solution(inst, dec.routes, max_vehicles=q.n_vehicles)
    if not ver.ok:
        return False, None, "verificador rejeitou: " + ", ".join(ver.codes)
    return True, frozenset(dec.routes), "aceita"


def validate_equivalence(inst: ProblemInstance, q: CVRPQubo) -> EquivalenceReport:
    import numpy as np

    exact = solve_exact(inst, q.n_vehicles)
    energies = _energies(q)
    total = len(energies)
    emin = float(energies.min())
    cex: List[str] = []

    # ---- E1: configuracoes consistentes (todas as penalidades nulas) ----------
    pen_q = build_cvrp_qubo(
        inst,
        penalty=1.0,
        capacity_mode=q.capacity_mode,
        num_positions=q.n_positions,
        include_cost=False,
    )
    pen_energies = _energies(pen_q)
    below = np.flatnonzero(pen_energies <= _TOL)
    found: Dict[Solution, List[float]] = {}
    e1_cost_ok = True
    for code in below.tolist():
        ok, sol, verdict = _classify(inst, q, code)
        if not ok:
            cex.append(f"E1: config consistente {code} (E={energies[code]}) mas {verdict}")
            e1_cost_ok = False
            continue
        cost = exact.all_solutions.get(sol)
        if cost is None:
            cex.append(f"E1: solucao {sorted(sol)} aceita pelo verificador mas ausente da referencia exata")
            e1_cost_ok = False
            continue
        if abs(float(energies[code]) - cost) > _TOL:
            cex.append(
                f"E1: energia {energies[code]} != custo {cost} para {sorted(sol)} (config {code})"
            )
            e1_cost_ok = False
        found.setdefault(sol, []).append(float(energies[code]))
    missing = set(exact.all_solutions) - set(found)
    for sol in missing:
        cex.append(f"E1: solucao viavel {sorted(sol)} nao representada no QUBO")
    e1_set_ok = not missing and all(s in exact.all_solutions for s in found)

    # ---- E2: minimos globais ------------------------------------------------
    mins = np.flatnonzero(energies <= emin + _TOL)
    min_solutions = set()
    e2_ok = True
    for code in mins.tolist():
        ok, sol, verdict = _classify(inst, q, code)
        if not ok:
            cex.append(f"E2: minimo global (config {code}) inviavel: {verdict}")
            e2_ok = False
        else:
            min_solutions.add(sol)
    if exact.optimal_cost is None:
        e2_ok = False
        cex.append("E2: referencia exata sem solucao viavel")
    else:
        if abs(emin - exact.optimal_cost) > _TOL:
            cex.append(f"E2: energia minima {emin} != custo otimo exato {exact.optimal_cost}")
            e2_ok = False
        if min_solutions != set(exact.optimal_solutions):
            cex.append(
                "E2: conjunto de solucoes nos minimos do QUBO difere dos otimos exatos "
                f"(QUBO={sorted(map(sorted, min_solutions))}, exato={sorted(map(sorted, exact.optimal_solutions))})"
            )
            e2_ok = False

    # ---- E3: separacao estrita ---------------------------------------------
    order = np.argsort(energies, kind="stable")
    min_v = min_i = None
    verdict_v = verdict_i = ""
    for code in order.tolist():
        ok, _, verdict = _classify(inst, q, code)
        if ok and min_v is None:
            min_v, verdict_v = float(energies[code]), verdict
        if not ok and min_i is None:
            min_i, verdict_i = float(energies[code]), verdict
        if min_v is not None and min_i is not None:
            break
    margin = None
    e3_ok = False
    if min_v is None:
        cex.append("E3: nenhuma configuracao viavel no QUBO")
    elif min_i is None:
        # nenhuma inviavel: separacao trivialmente verdadeira
        e3_ok = True
    else:
        margin = min_i - min_v
        e3_ok = min_i > min_v + _TOL
        if not e3_ok:
            cex.append(
                f"E3: min E inviavel ({min_i}) <= min E viavel ({min_v}); "
                f"inviavel de menor energia: {verdict_i}"
            )

    return EquivalenceReport(
        instance_id=inst.instance_id,
        n_variables=q.n_variables,
        n_quadratic_terms=q.n_quadratic_terms,
        penalty=q.penalty,
        n_configurations=total,
        exact_optimal_cost=exact.optimal_cost,
        exact_n_feasible=exact.n_feasible,
        exact_n_optimal=len(exact.optimal_solutions),
        qubo_min_energy=emin,
        n_global_minima_configs=int(len(mins)),
        n_global_minima_solutions=len(min_solutions),
        n_configs_consistent=int(len(below)),
        n_feasible_solutions_found_in_qubo=len(found),
        min_energy_viable=min_v,
        min_energy_inviable=min_i,
        separation_margin=margin,
        min_viable_verdict=verdict_v,
        min_inviable_verdict=verdict_i,
        e1_feasible_set_equal=e1_set_ok,
        e1_energy_equals_cost=e1_cost_ok,
        e2_minima_equal_optima=e2_ok,
        e3_strict_separation=e3_ok,
        counterexamples=cex,
    )
