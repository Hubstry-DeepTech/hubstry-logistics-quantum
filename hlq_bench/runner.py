"""
Executor do benchmark multissolver (E2-B, Trilha A).

Roda um protocolo pre-registrado (benchmarks/protocol_*.json) e grava UM
documento no contrato canonico (hlq_bench.contract). Toda solucao passa pelo
verificador independente; nada e reparado. Timeouts, erros, inviaveis e itens
pulados sao registrados como linhas, nunca descartados.

Uso (no GitHub Actions):
    python benchmark.py --protocol benchmarks/protocol_e2b.json --out artifacts/results_full.json
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core_layer import baselines
from core_layer.pipeline import solve_decomposed
from core_layer.qubo_cvrp import build_cvrp_qubo, decode_strict, max_positions, variable_count
from core_layer.qubo_sa import sample_qubo
from core_layer.verifier import verify_solution
from data_layer.cvrplib import read_cvrplib, read_cvrplib_best_known
from data_layer.download import download_verified, sha256_file
from data_layer.instance import IncomparableBKSError, ProblemInstance, Provenance
from data_layer.sources import OFFICIAL_CVRPLIB_BY_KEY

from core_layer import emissions
from . import contract, trackb

CACHE = ROOT / "data" / "cache" / "official-e2a" / "cvrplib"
PACKAGES = ("numpy", "vrplib", "ortools", "pyvrp", "dimod", "dwave-neal")

LIMITATIONS = [
    "Resultado de UMA execucao em runner compartilhado do GitHub Actions; tempos variam com a carga da maquina.",
    "BKS e a melhor solucao PUBLICADA; nao e otimo comprovado. Otimo so e declarado quando o CP-SAT retorna status optimal na propria execucao.",
    "Instancias CVRPLIB obtidas de espelho MIT (PyVRP/VRPLIB) com SHA-256 fixado; a BKS vem do .sol do mesmo espelho.",
    "Frota ilimitada (convencao CVRPLIB). Solvers que exigem numero de veiculos usam um teto tecnico (fleet_cap), nao pontuado pelo verificador.",
    "QUBO decomposto usa simulated annealing CLASSICO (dwave-neal); nenhum solver quantico, hibrido ou QPU foi executado e nada aqui indica vantagem quantica.",
    "Trilha B (LoggiBUD/OSRM) nao faz parte deste documento; as trilhas nao se misturam.",
]


# --------------------------------------------------------------------------
def _git_commit() -> str:
    env = os.environ.get("HLQ_GIT_COMMIT") or os.environ.get("GITHUB_SHA")
    if env:
        return env
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def _cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def _mem_gb() -> Optional[float]:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                return round(int(line.split()[1]) / 1024 / 1024, 2)
    except OSError:
        pass
    return None


def _gpu_info() -> Optional[Dict[str, Any]]:
    """GPU e driver via nvidia-smi, se existir (protocolos GPU); None caso contrario."""
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            text=True, timeout=20).strip().splitlines()
    except Exception:  # noqa: BLE001
        return None
    gpus = []
    for line in out:
        name, drv, mem = [x.strip() for x in line.split(",")]
        gpus.append({"name": name, "driver": drv, "memory": mem})
    return {"gpus": gpus}


def environment() -> Dict[str, Any]:
    env = _environment_base()
    gpu = _gpu_info()
    if gpu:
        env["gpu"] = gpu
    if os.environ.get("HLQ_SOFTWARE_STACK"):
        env["software_stack"] = os.environ["HLQ_SOFTWARE_STACK"]
    if os.environ.get("HLQ_COMPUTE_PLATFORM"):
        env["compute_platform"] = os.environ["HLQ_COMPUTE_PLATFORM"]
    return env


def _environment_base() -> Dict[str, Any]:
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_model": _cpu_model(),
        "cpu_count": os.cpu_count(),
        "mem_total_gb": _mem_gb(),
        "runner": os.environ.get("RUNNER_NAME") or os.environ.get("RUNNER_OS") or "local",
        "github_run_id": os.environ.get("GITHUB_RUN_ID"),
    }


def versions(extra: Tuple[str, ...] = ()) -> Dict[str, Optional[str]]:
    out: Dict[str, Optional[str]] = {}
    for p in PACKAGES + tuple(extra):
        try:
            out[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            out[p] = None
    return out


# --------------------------------------------------------------------------
def load_instances(protocol: Dict[str, Any]) -> Tuple[List[ProblemInstance], List[Dict[str, Any]], Dict[str, int]]:
    """Carrega instancias do cache verificado por SHA-256 (baixa se faltar)."""
    insts: List[ProblemInstance] = []
    records: List[Dict[str, Any]] = []
    bks_routes: Dict[str, int] = {}
    import vrplib

    for spec in protocol["instances"]:
        vrp_a = OFFICIAL_CVRPLIB_BY_KEY[spec["vrp"]]
        sol_a = OFFICIAL_CVRPLIB_BY_KEY[spec["sol"]]
        paths = {}
        for a in (vrp_a, sol_a):
            p = CACHE / a.key
            if not p.exists() or sha256_file(p) != a.sha256:
                p = download_verified(a.url, a.sha256, CACHE)
            paths[a.key] = p
        prov = Provenance(
            source_name=vrp_a.source_name, url=vrp_a.url, version=vrp_a.version,
            license=vrp_a.license, sha256=vrp_a.sha256, nature=vrp_a.nature,
            retrieved_at=vrp_a.retrieved_at,
        )
        bks = read_cvrplib_best_known(paths[sol_a.key], source=sol_a.url)
        inst = read_cvrplib(paths[vrp_a.key], prov, best_known=bks)
        sol = vrplib.read_solution(str(paths[sol_a.key]))
        bks_routes[inst.instance_id] = len(sol["routes"])
        insts.append(inst)
        records.append({
            "instance_id": inst.instance_id,
            "track": protocol["track"],
            "n_customers": len(inst.customers),
            "capacity": inst.capacity,
            "matrix_origin": inst.cost_convention.matrix_origin.value,
            "rounding": inst.cost_convention.rounding,
            "source": {"url": vrp_a.url, "sha256": vrp_a.sha256, "license": vrp_a.license,
                       "nature": vrp_a.nature.value, "version": vrp_a.version},
            "best_known": {"cost": bks.cost, "kind": bks.kind.value, "source": sol_a.url,
                           "sha256": sol_a.sha256, "n_routes": bks_routes[inst.instance_id]},
        })
    return insts, records, bks_routes


# --------------------------------------------------------------------------
def _global_qubo(inst: ProblemInstance, k: int, spec: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Sem decomposicao: um unico QUBO global com K = rotas da BKS (ablacao)."""
    t0 = time.perf_counter()
    import dataclasses

    # K = numero de rotas da BKS; sem BKS na sub-instancia para poder declarar K.
    sub = dataclasses.replace(inst, num_vehicles=k, best_known=None)
    # Contagem de variaveis pela formula (S04) ANTES de montar o QUBO: evita
    # construir modelos enormes que seriam pulados de qualquer forma.
    p_pos = max_positions([int(sub.demands[c]) for c in sub.customers], int(sub.capacity))
    n_est = variable_count(len(sub.customers), k, p_pos, int(sub.capacity))
    if n_est > spec.get("max_variables", 5000):
        return {"routes": [], "time_s": time.perf_counter() - t0, "status": "skipped",
                "meta": {"reason": f"N={n_est} > max_variables={spec.get('max_variables', 5000)}",
                         "n_variables": n_est, "vehicles_k": k, "positions": p_pos}}
    q = build_cvrp_qubo(sub)
    if q.n_variables > spec.get("max_variables", 5000):
        return {"routes": [], "time_s": time.perf_counter() - t0, "status": "skipped",
                "meta": {"reason": f"N={q.n_variables} > max_variables={spec.get('max_variables', 5000)}",
                         "n_variables": q.n_variables, "vehicles_k": k}}
    samples = sample_qubo(q, sampler=spec["sampler"], num_reads=spec["num_reads"],
                          num_sweeps=spec["num_sweeps"], seed=seed)
    chosen, n_feas = None, 0
    for s in sorted(samples, key=lambda s: s.energy):
        dec = decode_strict(q, s.x)
        if dec.routes is None:
            continue
        if not verify_solution(sub, dec.routes, max_vehicles=k).ok:
            continue
        n_feas += 1
        if chosen is None:
            chosen = (dec.routes, s.energy)
    meta = {"n_variables": q.n_variables, "n_quadratic_terms": q.n_quadratic_terms,
            "vehicles_k": k, "positions": q.n_positions, "n_reads": len(samples),
            "n_feasible_reads": n_feas,
            "min_energy_any_read": min(s.energy for s in samples)}
    if chosen is None:
        return {"routes": [], "time_s": time.perf_counter() - t0, "status": "ok", "meta": meta}
    meta["best_feasible_energy"] = chosen[1]
    return {"routes": [list(r) for r in chosen[0]], "time_s": time.perf_counter() - t0,
            "status": "ok", "meta": meta}


def _run_solver(inst: ProblemInstance, spec: Dict[str, Any], seed: int, k_bks: int) -> Dict[str, Any]:
    kind = spec["kind"]
    if kind == "greedy_nn":
        return baselines.greedy_nn(inst)
    if kind == "ortools":
        return baselines.ortools_routing(inst, spec["time_limit_s"], seed)
    if kind == "pyvrp":
        return baselines.pyvrp_solve(inst, spec["time_limit_s"], seed)
    if kind == "cpsat":
        return baselines.cpsat_solve(inst, spec["time_limit_s"], seed)
    if kind == "cuopt":
        from core_layer import cuopt_solver

        return cuopt_solver.solve(inst, spec["time_limit_s"], seed)
    if kind == "global_qubo":
        return _global_qubo(inst, k_bks, spec, seed)
    if kind == "decomposed":
        res = solve_decomposed(
            inst, cluster_method=spec["cluster_method"], max_cluster_size=spec["max_cluster_size"],
            sequencer=spec["sequencer"], sampler=spec.get("sampler", "neal"),
            num_reads=spec.get("num_reads", 0), num_sweeps=spec.get("num_sweeps", 0), seed=seed,
            capacity_in_qubo=spec.get("capacity_in_qubo", True),
        )
        qs = [c for c in res.clusters if c.sequencer == "qubo_sa"]
        meta: Dict[str, Any] = {
            "config": res.config, "n_clusters": len(res.clusters),
            "cluster_sizes": sorted(len(c.customers) for c in res.clusters),
            "pipeline_violations": res.violations,
        }
        if qs:
            meta.update(
                max_cluster_variables=max(c.n_variables for c in qs),
                clusters_without_feasible_read=sum(1 for c in qs if c.n_feasible_reads == 0),
                feasible_read_fraction_mean=sum(c.n_feasible_reads / max(1, c.n_reads) for c in qs) / len(qs),
            )
        return {"routes": res.routes if res.feasible else [], "time_s": res.time_s,
                "status": "ok" if res.feasible else "infeasible", "meta": meta}
    raise ValueError(f"solver kind desconhecido: {kind}")


def _row(inst: ProblemInstance, spec: Dict[str, Any], seed: int, out: Dict[str, Any], keep_routes: bool) -> Dict[str, Any]:
    status = out["status"]
    routes = out.get("routes") or []
    feasible, cost, gap, violations = False, None, None, []
    if status in ("ok", "optimal", "timeout_feasible", "infeasible") and routes:
        ver = verify_solution(inst, routes)
        feasible = ver.ok
        violations = [f"{v.code}: {v.message}" for v in ver.violations][:10]
        if feasible:
            cost = ver.cost
            try:
                gap = inst.gap_vs_bks(cost)
            except IncomparableBKSError:
                gap = None
    elif status in ("ok", "optimal", "timeout_feasible"):
        violations = ["OMISSION: nenhuma rota devolvida"]
    if status in ("ok", "optimal", "timeout_feasible") and not feasible:
        status = "infeasible"
    meta = dict(out.get("meta") or {})
    meta.setdefault("pipeline_violations", [])
    row = {
        "instance_id": inst.instance_id, "solver_id": spec["id"], "group": spec["group"],
        "seed": seed, "status": status, "time_s": round(out["time_s"], 4),
        "feasible": feasible, "violations": violations, "cost": cost,
        "n_routes": len(routes) if feasible else None, "gap_vs_bks_pct": gap, "meta": meta,
    }
    if feasible:
        row["gap_vs_reference_pct"] = None
    if keep_routes and feasible:
        row["routes"] = routes
    return row


LIMITATIONS_B = [
    "Trilha B: instancia DERIVADA do OpenStreetMap (ODbL) com demandas SINTETICAS; NAO e LoggiBUD (dados do LoggiBUD inacessiveis; ver PROVENANCE).",
    "Matriz de distancia viaria do OSRM local (Docker, so no GitHub Actions); sem BKS: a referencia e a melhor solucao experimental entre os solvers deste protocolo (nao e otimo).",
    "Uma execucao em runner compartilhado; tempos variam. Uma instancia, cinco sementes; sem intervalo de confianca.",
    "QUBO e modalidade EXPERIMENTAL com SA classico (dwave-neal); nenhum solver quantico foi executado; a configuracao vem do E2-B, sem nova campanha de ajuste.",
    "Emissoes: ESTIMATIVAS (CO2 fossil no veiculo, consumo = hipotese de cenario, CH4/N2O fora); distancia menor nao e reducao medida de emissao; sem linha de base.",
    "Trilha A (CVRPLIB/BKS) e Trilha B nao se misturam.",
]


def finalize_track_b(protocol: Dict[str, Any], records: List[Dict[str, Any]], runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Referencia = melhor solucao experimental; gaps contra ela; emissoes estimadas."""
    factors = emissions.load_factors()
    profile = protocol.get("emissions_profile", "van_diesel")
    for rec in records:
        feas = [r for r in runs if r["instance_id"] == rec["instance_id"] and r["feasible"]]
        if not feas:
            continue
        best = min(feas, key=lambda r: (r["cost"], r["solver_id"], r["seed"]))
        rec["reference"] = {"kind": "best_experimental", "cost": best["cost"],
                            "solver_id": best["solver_id"], "seed": best["seed"],
                            "note": "melhor custo viavel entre todos os solvers/sementes deste protocolo; nao e otimo"}
        for r in feas:
            r["gap_vs_reference_pct"] = 100.0 * (r["cost"] - best["cost"]) / best["cost"]
            est = emissions.estimate(r["cost"] / 1000.0, profile, factors=factors)
            r["meta"]["emissions_estimate"] = {
                "kind": est["kind"], "profile": profile, "distance_km": est["distance_km"],
                "fuel_l_estimated": est["fuel_l_estimated"],
                "co2_fossil_kg_estimated": est["co2_fossil_kg_estimated"],
            }
    ref_est = emissions.estimate(1.0, profile, factors=factors)
    return {"kind": ref_est["kind"], "factors_version": factors["version"], "profile": profile,
            "kg_co2_per_l": ref_est["kg_co2_per_l"], "assumptions": ref_est["assumptions"],
            "limitations": ref_est["limitations"], "factors_file": "config/emission_factors.json"}


def prune_routes(runs: List[Dict[str, Any]]) -> None:
    """Mantem rotas apenas da melhor execucao viavel por (instancia, solver)."""
    best: Dict[tuple, Dict[str, Any]] = {}
    for r in runs:
        k = (r["instance_id"], r["solver_id"])
        if r["feasible"] and (k not in best or r["cost"] < best[k]["cost"]):
            best[k] = r
    for r in runs:
        if r.get("routes") is not None and best.get((r["instance_id"], r["solver_id"])) is not r:
            r.pop("routes", None)


def run_protocol(protocol: Dict[str, Any], protocol_path: Path, out_path: Path, keep: str = "all",
                 loader=None) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if loader is None:
        loader = trackb.load_prepared if protocol.get("track") == "B" else load_instances
    insts, inst_records, bks_routes = loader(protocol)
    runs: List[Dict[str, Any]] = []
    seeds_all = protocol["seeds"]
    only = os.environ.get("HLQ_BENCH_ONLY_SOLVERS")
    only_set = set(only.split(",")) if only else None
    for inst in insts:
        for spec in protocol["solvers"]:
            if only_set and spec["id"] not in only_set:
                continue
            if spec.get("instances") and inst.instance_id not in spec["instances"]:
                continue
            seeds = seeds_all if spec.get("seeds", "all") == "all" else [seeds_all[0]]
            for seed in seeds:
                try:
                    out = _run_solver(inst, spec, seed, bks_routes[inst.instance_id])
                except Exception as exc:  # erro registrado, nunca engolido
                    out = {"routes": [], "time_s": 0.0, "status": "error",
                           "meta": {"error": f"{type(exc).__name__}: {exc}",
                                    "traceback": traceback.format_exc()[-800:]}}
                row = _row(inst, spec, seed, out, keep_routes=True)
                runs.append(row)
                print(f"[{inst.instance_id}] {spec['id']:<34} seed={seed} {row['status']:<19} "
                      f"feasible={row['feasible']} cost={row['cost']} gap={row['gap_vs_bks_pct']} t={row['time_s']}s",
                      flush=True)
    emission_model = None
    if protocol.get("track") == "B":
        emission_model = finalize_track_b(protocol, inst_records, runs)
    if keep == "best":
        prune_routes(runs)

    doc = {
        "schema": contract.SCHEMA,
        "run": {
            "run_id": os.environ.get("GITHUB_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%SZ"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "command": " ".join(["python", "benchmark.py", "--protocol", os.path.relpath(protocol_path, ROOT),
                                 "--out", str(out_path)]),
            "git_commit": _git_commit(),
            "protocol_id": protocol["protocol_id"],
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "total_seconds": round(time.perf_counter() - t0, 2),
            "environment": environment(),
            "versions": versions(tuple(protocol.get("extra_packages", ()))),
        },
        "protocol": protocol,
        "instances": inst_records,
        "runs": runs,
        "aggregates": contract.aggregate(runs),
        "limitations": protocol.get("limitations") or (LIMITATIONS if protocol.get("track") != "B" else LIMITATIONS_B),
    }
    if emission_model is not None:
        doc["emission_model"] = emission_model
    errors = contract.validate(doc)
    if errors:
        raise RuntimeError("documento fora do contrato: " + "; ".join(errors[:5]))
    return doc


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark multissolver E2-B (Trilha A)")
    ap.add_argument("--protocol", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--keep-routes", choices=("all", "best"), default="all")
    ap.add_argument("--best-out", type=Path, default=None,
                    help="grava tambem uma copia compacta (rotas so da melhor execucao)")
    args = ap.parse_args(argv)
    protocol_path = args.protocol if args.protocol.is_absolute() else ROOT / args.protocol
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    doc = run_protocol(protocol, protocol_path, args.out, keep=args.keep_routes)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.best_out:
        import copy

        compact = copy.deepcopy(doc)
        prune_routes(compact["runs"])
        assert contract.validate(compact) == []
        args.best_out.parent.mkdir(parents=True, exist_ok=True)
        args.best_out.write_text(json.dumps(compact, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"copia compacta gravada em {args.best_out}")
    print(f"resultado gravado em {args.out} ({len(doc['runs'])} execucoes, {doc['run']['total_seconds']} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
