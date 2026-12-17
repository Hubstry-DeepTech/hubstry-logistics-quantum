#!/usr/bin/env python3
"""Resumo em Markdown (Job Summary / relatorio) a partir do contrato canonico."""

import json
import sys


def fmt(v, nd=2):
    return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def main(path):
    doc = json.load(open(path, encoding="utf-8"))
    run = doc["run"]
    print(f"## E2-B benchmark - protocolo `{run['protocol_id']}`\n")
    print(f"commit `{run['git_commit'][:10]}` | run `{run['run_id']}` | {run['total_seconds']} s | "
          f"Python {run['environment']['python']} | {run['environment']['cpu_model']} ({run['environment']['cpu_count']} vCPU)\n")
    print("versoes: " + ", ".join(f"{k} {v}" for k, v in run["versions"].items()) + "\n")
    for inst in doc["instances"]:
        bk = inst["best_known"]
        print(f"### {inst['instance_id']} (n={inst['n_customers']}, C={inst['capacity']:g}, BKS={bk['cost']:g} [{bk['kind']}])\n")
        print("| grupo | solver | exec | viaveis | melhor | media | melhor gap % | gap medio % | tempo medio s | timeouts | erros |")
        print("|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|")
        for a in doc["aggregates"]:
            if a["instance_id"] != inst["instance_id"]:
                continue
            print(f"| {a['group']} | {a['solver_id']} | {a['n_runs']} | {a['n_feasible']} | {fmt(a['best_cost'], 0)} | "
                  f"{fmt(a['mean_cost'])} | {fmt(a['best_gap_pct'])} | {fmt(a['mean_gap_pct'])} | "
                  f"{fmt(a['mean_time_s'])} | {a['n_timeouts']} | {a['n_errors']} |")
        print()
    infeasible = [r for r in doc["runs"] if not r["feasible"]]
    print(f"Execucoes inviaveis/sem solucao: {len(infeasible)} de {len(doc['runs'])}.")


if __name__ == "__main__":
    main(sys.argv[1])
