"""
Adaptador de leitura para o dashboard (E2-B): carrega o contrato canonico
`hlq.benchmark-results/1`, valida e monta tabelas simples. Stdlib; sem Streamlit.

Nao existe dado de reserva (fallback): se o arquivo falta ou e invalido, o
dashboard mostra o erro, nunca numeros embutidos.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import contract

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "results" / "benchmark_results.json"

GROUP_LABELS = {
    "baseline": "Baselines classicos",
    "exact": "Exato / CP-SAT (limite de tempo)",
    "qubo_decomposed": "QUBO decomposto + SA classico",
    "ablation": "Ablacao",
    "qubo_experimental": "QUBO decomposto (modalidade EXPERIMENTAL)",
    "sensitivity": "Sensibilidade (exploratorio, pos-hoc)",
}


def load_results(path: Path = DEFAULT_PATH) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Devolve (documento, erros). Documento e None se ausente/invalido."""
    path = Path(path)
    if not path.exists():
        return None, [f"arquivo de resultados ausente: {path}"]
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"nao foi possivel ler {path}: {exc}"]
    errors = contract.validate(doc)
    return (None, errors) if errors else (doc, [])


RESULTS_DIR = DEFAULT_PATH.parent
TRACK_FILES = ("benchmark_results.json", "trackb_results.json")


def available_results(directory: Path = RESULTS_DIR) -> List[Path]:
    """Arquivos de resultados das trilhas (A e B) presentes e VALIDOS no contrato."""
    out = []
    for name in TRACK_FILES:
        doc, _ = load_results(Path(directory) / name)
        if doc is not None:
            out.append(Path(directory) / name)
    return out


def track_of(doc: Dict[str, Any]) -> str:
    return doc["instances"][0].get("track", "A")


def reference_of(doc: Dict[str, Any], instance_id: str) -> Optional[Dict[str, Any]]:
    for i in doc["instances"]:
        if i["instance_id"] == instance_id:
            return i.get("reference")
    return None


def emission_rows(doc: Dict[str, Any], instance_id: str) -> List[Dict[str, Any]]:
    """Emissoes ESTIMADAS (nao medidas) da melhor execucao viavel de cada solver (Trilha B)."""
    best: Dict[str, Dict[str, Any]] = {}
    for r in doc["runs"]:
        if r["instance_id"] == instance_id and r["feasible"] and (r.get("meta") or {}).get("emissions_estimate"):
            if r["solver_id"] not in best or r["cost"] < best[r["solver_id"]]["cost"]:
                best[r["solver_id"]] = r
    rows = []
    for sid, r in sorted(best.items()):
        e = r["meta"]["emissions_estimate"]
        c = e["co2_fossil_kg_estimated"]
        rows.append({"solver": sid, "distancia_km": round(e["distance_km"], 2),
                     "CO2_fossil_kg_estimado_baixo": round(c["low"], 2),
                     "CO2_fossil_kg_estimado_central": round(c["central"], 2),
                     "CO2_fossil_kg_estimado_alto": round(c["high"], 2)})
    return rows


def instance_ids(doc: Dict[str, Any]) -> List[str]:
    return [i["instance_id"] for i in doc["instances"]]


def summary_rows(doc: Dict[str, Any], instance_id: str) -> List[Dict[str, Any]]:
    """Uma linha por solver: viabilidade, custo, gap contra BKS e tempo."""
    out = []
    for a in doc["aggregates"]:
        if a["instance_id"] != instance_id:
            continue
        out.append({
            "grupo": GROUP_LABELS.get(a["group"], a["group"]),
            "solver": a["solver_id"],
            "execucoes": a["n_runs"],
            "viaveis": a["n_feasible"],
            "taxa_viavel": round(a["feasible_rate"], 3),
            "melhor_custo": a["best_cost"],
            "custo_medio": None if a["mean_cost"] is None else round(a["mean_cost"], 2),
            "melhor_gap_%": None if a.get("best_gap_pct") is None else round(a["best_gap_pct"], 2),
            "gap_medio_%": None if a.get("mean_gap_pct") is None else round(a["mean_gap_pct"], 2),
            **({"melhor_gap_ref_%": None if a.get("best_gap_ref_pct") is None else round(a["best_gap_ref_pct"], 2),
                "gap_medio_ref_%": None if a.get("mean_gap_ref_pct") is None else round(a["mean_gap_ref_pct"], 2)}
               if "best_gap_ref_pct" in a else {}),
            "tempo_medio_s": None if a["mean_time_s"] is None else round(a["mean_time_s"], 2),
            "timeouts": a["n_timeouts"],
            "erros": a["n_errors"],
        })
    return out


def best_routes(doc: Dict[str, Any], instance_id: str, solver_id: str) -> Optional[List[List[int]]]:
    best = None
    for r in doc["runs"]:
        if (r["instance_id"], r["solver_id"]) == (instance_id, solver_id) and r["feasible"] and r.get("routes"):
            if best is None or r["cost"] < best["cost"]:
                best = r
    return None if best is None else best["routes"]


def bks_of(doc: Dict[str, Any], instance_id: str) -> Optional[Dict[str, Any]]:
    for i in doc["instances"]:
        if i["instance_id"] == instance_id:
            return i["best_known"]
    return None
