#!/usr/bin/env python3
"""
Executa a validacao S04 e grava docs/validation/s04_results.json.

Comando:   python tools/s04_validate.py
Requer:    numpy (enumeracao). Opcionais: ortools (verificacao cruzada CP-SAT),
           dimod (contraexemplo da formulacao legada).

Todos os numeros do relatorio vem desta execucao (comando, versoes, tempos e
plataforma ficam no JSON). Nada e estimado.
"""

from __future__ import annotations

import json
import os
import platform
import sys
import time
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from core_layer.exact_cvrp import solve_exact  # noqa: E402
from core_layer.qubo_cvrp import CAPACITY_EQUALITY_NO_SLACK, build_cvrp_qubo  # noqa: E402
from core_layer.qubo_validation import validate_equivalence  # noqa: E402
from core_layer.verifier import verify_solution  # noqa: E402
from s04_fixtures import F1, F2, F2B, F3, make_cvrp  # noqa: E402


def _version(mod: str):
    try:
        return __import__(mod).__version__
    except Exception:
        return None


def _run(tag, inst, **kw):
    q = build_cvrp_qubo(inst, **kw)
    t0 = time.perf_counter()
    rep = validate_equivalence(inst, q)
    dt = time.perf_counter() - t0
    row = dict(rep.__dict__)
    row.update(
        tag=tag,
        build_options={k: (v if not hasattr(v, "value") else v) for k, v in kw.items()},
        n_positions=q.n_positions,
        n_vehicles=q.n_vehicles,
        capacity=q.capacity,
        slack_bits=len(q.slack_coeffs),
        passed=rep.passed,
        validation_seconds=round(dt, 3),
    )
    return row


def _cpsat(inst):
    try:
        from core_layer.exact_cvrp import cpsat_optimal_cost

        return cpsat_optimal_cost(inst)
    except ImportError:
        return None


def _legacy():
    try:
        import dimod
    except ImportError:
        return {"executed": False, "reason": "dimod nao instalado"}
    from core_layer.quantum_optimizer import QuboVRPOptimizer

    inst = make_cvrp("legacy-probe-C20", F3.matrix, (0, 3, 2, 3), 20, 2)
    opt = QuboVRPOptimizer([list(r) for r in inst.matrix], list(inst.demands), seed=42)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        bqm = opt._build_bqm()
    lowest = dimod.ExactSolver().sample(bqm).lowest()
    sample = next(iter(lowest.samples()))
    raw = [
        [i for i in range(1, opt.n_nodes) if sample.get(f"x_{v}_{i}", 0) == 1]
        for v in range(opt.n_vehicles)
    ]
    raw = [r for r in raw if r]
    ver = verify_solution(inst, raw)
    return {
        "executed": True,
        "n_variables": len(bqm.variables),
        "global_min_energy": float(lowest.first.energy),
        "n_global_minima": len(lowest),
        "raw_routes_at_global_min": raw,
        "verifier_ok": ver.ok,
        "verifier_codes": list(ver.codes),
    }


def main() -> int:
    t0 = time.perf_counter()
    fixtures = [F1, F2, F2B, F3]
    out = {
        "command": "python tools/s04_validate.py",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": _version("numpy"),
            "ortools": _version("ortools"),
            "dimod": _version("dimod"),
        },
        "fixtures": {},
        "corrected_formulation": [],
        "negative_controls": [],
        "cpsat_cross_check": [],
    }
    for f in fixtures:
        out["fixtures"][f.instance_id] = {
            "n_customers": len(f.customers),
            "demands": list(f.demands),
            "capacity": f.capacity,
            "num_vehicles": f.num_vehicles,
            "matrix": [list(r) for r in f.matrix],
        }
        out["corrected_formulation"].append(_run("corrected", f))
        ex = solve_exact(f)
        cp = _cpsat(f)
        out["cpsat_cross_check"].append(
            {
                "instance": f.instance_id,
                "enumeration_optimum": ex.optimal_cost,
                "cpsat_optimum": cp,
                "agree": None if cp is None else cp == ex.optimal_cost,
            }
        )
    for f in (F1, F3):
        out["negative_controls"].append(_run("weak_penalty(penalty=1)", f, penalty=1))
    for f in (F1, F2B, F3):
        out["negative_controls"].append(
            _run("equality_no_slack", f, capacity_mode=CAPACITY_EQUALITY_NO_SLACK)
        )
    out["legacy_formulation_counterexample"] = _legacy()
    out["total_seconds"] = round(time.perf_counter() - t0, 3)

    path = os.path.join(ROOT, "docs", "validation", "s04_results.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False, default=str)
        fh.write("\n")

    ok = all(r["passed"] for r in out["corrected_formulation"])
    for r in out["corrected_formulation"]:
        print(f"[corrigida] {r['instance_id']:<22} N={r['n_variables']:>2} passou={r['passed']}")
    for r in out["negative_controls"]:
        print(f"[controle ] {r['instance_id']:<22} {r['tag']:<24} passou={r['passed']} (esperado: False, exceto F1 igualdade)")
    print(f"resultado gravado em {os.path.relpath(path, ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
