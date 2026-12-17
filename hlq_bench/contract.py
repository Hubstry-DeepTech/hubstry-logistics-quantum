"""
Contrato canonico de resultados de benchmark (E2-B), versao 1.

UM unico formato JSON para produtor (hlq_bench.runner / benchmark.py) e
consumidores (dashboard, relatorios). Substitui os dois ``benchmark_results.json``
legados (preservados em docs/legacy/ com hash).

Estrutura (schema ``hlq.benchmark-results/1``)::

    {
      "schema": "hlq.benchmark-results/1",
      "run":        {run_id, created_at, command, git_commit, protocol_id,
                     protocol_sha256, environment{...}, versions{...}},
      "protocol":   {...},                      # copia do protocolo executado
      "instances":  [{instance_id, track, n_customers, capacity,
                      matrix_origin, rounding, source{url, sha256, license,
                      nature, version}, best_known{cost, kind, source}|null}],
      "runs":       [{instance_id, solver_id, group, seed, status, time_s,
                      feasible, violations[], cost|null, n_routes|null,
                      gap_vs_bks_pct|null, routes?, meta{}}],
      "aggregates": [{instance_id, solver_id, group, n_runs, n_feasible,
                      feasible_rate, n_timeouts, n_errors, best_cost, mean_cost,
                      std_cost, best_gap_pct, mean_gap_pct, mean_time_s}],
      "limitations": [str, ...]
    }

Trilha B (matriz OSRM, sem BKS): ``instances[i].best_known`` e ``null`` e
``instances[i].reference`` traz a MELHOR SOLUCAO EXPERIMENTAL entre os solvers do
proprio protocolo ({kind: "best_experimental", cost, solver_id, seed}); as runs
ganham ``gap_vs_reference_pct`` e ``gap_vs_bks_pct`` permanece ``null``. Um
documento tem uma unica trilha (A ou B); as trilhas nunca se misturam.

``status``: ok | optimal | timeout_feasible | timeout_no_solution | error |
skipped | infeasible. ``feasible`` e SEMPRE o veredito do verificador
independente. ``gap_vs_bks_pct`` so existe para solucao viavel na Trilha A,
com a matriz original (a BKS nao e otimo comprovado; ver ``best_known.kind``).
"""

from __future__ import annotations

import statistics
from typing import Any, Dict, List

SCHEMA = "hlq.benchmark-results/1"
STATUSES = {
    "ok", "optimal", "timeout_feasible", "timeout_no_solution",
    "error", "skipped", "infeasible",
}
RUN_KEYS = {
    "instance_id", "solver_id", "group", "seed", "status", "time_s",
    "feasible", "violations", "cost", "n_routes", "gap_vs_bks_pct", "meta",
}
AGG_KEYS = {
    "instance_id", "solver_id", "group", "n_runs", "n_feasible", "feasible_rate",
    "n_timeouts", "n_errors", "best_cost", "mean_cost", "std_cost",
    "best_gap_pct", "mean_gap_pct", "mean_time_s",
}


def aggregate(runs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Agrega por (instancia, solver). Somente execucoes viaveis entram em custo/gap."""
    keys: List[tuple] = []
    for r in runs:
        k = (r["instance_id"], r["solver_id"], r["group"])
        if k not in keys:
            keys.append(k)
    out = []
    for inst, solver, group in keys:
        rs = [r for r in runs if (r["instance_id"], r["solver_id"], r["group"]) == (inst, solver, group)]
        feas = [r for r in rs if r["feasible"] and r["cost"] is not None]
        costs = [r["cost"] for r in feas]
        gaps = [r["gap_vs_bks_pct"] for r in feas if r.get("gap_vs_bks_pct") is not None]
        times = [r["time_s"] for r in rs if r.get("time_s") is not None]
        ref_gaps = [r["gap_vs_reference_pct"] for r in feas if r.get("gap_vs_reference_pct") is not None]
        out.append({
            "best_gap_ref_pct": min(ref_gaps) if ref_gaps else None,
            "mean_gap_ref_pct": statistics.fmean(ref_gaps) if ref_gaps else None,
            "instance_id": inst, "solver_id": solver, "group": group,
            "n_runs": len(rs),
            "n_feasible": len(feas),
            "feasible_rate": len(feas) / len(rs) if rs else 0.0,
            "n_timeouts": sum(1 for r in rs if r["status"].startswith("timeout")),
            "n_errors": sum(1 for r in rs if r["status"] == "error"),
            "best_cost": min(costs) if costs else None,
            "mean_cost": statistics.fmean(costs) if costs else None,
            "std_cost": statistics.pstdev(costs) if len(costs) > 1 else (0.0 if costs else None),
            "best_gap_pct": min(gaps) if gaps else None,
            "mean_gap_pct": statistics.fmean(gaps) if gaps else None,
            "mean_time_s": statistics.fmean(times) if times else None,
        })
    return out


def validate(doc: Dict[str, Any]) -> List[str]:
    """Valida o documento; devolve lista de erros (vazia = valido)."""
    err: List[str] = []
    if not isinstance(doc, dict):
        return ["documento nao e objeto"]
    if doc.get("schema") != SCHEMA:
        err.append(f"schema deve ser {SCHEMA!r}")
    for sec in ("run", "protocol", "instances", "runs", "aggregates", "limitations"):
        if sec not in doc:
            err.append(f"secao ausente: {sec}")
    if err:
        return err
    for key in ("run_id", "created_at", "command", "git_commit", "protocol_id",
                "protocol_sha256", "environment", "versions"):
        if key not in doc["run"]:
            err.append(f"run.{key} ausente")
    ids = set()
    tracks = {inst.get("track") for inst in doc["instances"]}
    if len(tracks) > 1:
        err.append("Trilhas A e B nao se misturam no mesmo documento")
    for i, inst in enumerate(doc["instances"]):
        for key in ("instance_id", "track", "n_customers", "capacity", "matrix_origin",
                    "rounding", "source", "best_known"):
            if key not in inst:
                err.append(f"instances[{i}].{key} ausente")
        ids.add(inst.get("instance_id"))
        for key in ("url", "sha256", "license", "nature", "version"):
            if key not in inst.get("source", {}):
                err.append(f"instances[{i}].source.{key} ausente")
        bk = inst.get("best_known")
        if bk is not None and bk.get("kind") not in ("BKS", "otimo_comprovado"):
            err.append(f"instances[{i}].best_known.kind invalido")
        track = inst.get("track")
        if track not in ("A", "B"):
            err.append(f"instances[{i}].track deve ser A ou B")
        if track == "A" and (bk is None or inst.get("matrix_origin") != "original"):
            err.append(f"instances[{i}]: Trilha A exige BKS e matriz original")
        if track == "B":
            if bk is not None:
                err.append(f"instances[{i}]: Trilha B nao tem BKS (matriz substituida)")
            ref = inst.get("reference")
            if not ref or ref.get("kind") != "best_experimental":
                err.append(f"instances[{i}]: Trilha B exige reference.kind == best_experimental")
            if inst.get("matrix_origin") == "original":
                err.append(f"instances[{i}]: Trilha B nao usa matriz original")
    for i, r in enumerate(doc["runs"]):
        miss = RUN_KEYS - set(r)
        if miss:
            err.append(f"runs[{i}] sem {sorted(miss)}")
            continue
        if r["status"] not in STATUSES:
            err.append(f"runs[{i}].status invalido: {r['status']}")
        if r["instance_id"] not in ids:
            err.append(f"runs[{i}] instancia desconhecida")
        if r["feasible"] and r["cost"] is None:
            err.append(f"runs[{i}] viavel sem custo")
        if not r["feasible"] and (r["cost"] is not None or r["gap_vs_bks_pct"] is not None
                                  or r.get("gap_vs_reference_pct") is not None):
            err.append(f"runs[{i}] inviavel nao pode ter custo/gap")
    for i, a in enumerate(doc["aggregates"]):
        miss = AGG_KEYS - set(a)
        if miss:
            err.append(f"aggregates[{i}] sem {sorted(miss)}")
    return err
