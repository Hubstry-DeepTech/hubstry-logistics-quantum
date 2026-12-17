"""
Hubstry DeepTech - Painel de resultados do benchmark (E2-B).

Le SOMENTE o contrato canonico `hlq.benchmark-results/1`
(results/benchmark_results.json). Nao ha dados embutidos nem reserva: sem arquivo
valido, mostra o erro. Os numeros sao de uma execucao em runner do GitHub Actions
(Trilha A, CVRPLIB). O painel nao valida maturidade (TRL), nao mede emissoes e
nao indica vantagem quantica.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import streamlit as st
except ImportError:
    print("ERROR: streamlit nao instalado. Execute:")
    print("  python -m pip install -r dashboard/requirements.txt")
    sys.exit(1)

try:
    import pandas as pd
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

from hlq_bench import dashboard_view as view

RESULTS_PATH = Path(os.environ.get("HLQ_RESULTS", str(view.DEFAULT_PATH)))

st.set_page_config(page_title="Hubstry | Benchmark CVRP", page_icon="📊", layout="wide")
st.title("Benchmark multissolver CVRP - Trilha A (CVRPLIB)")

doc, errors = view.load_results(RESULTS_PATH)
if doc is None:
    st.error("Resultados indisponiveis. Nenhum dado de reserva e exibido.")
    for e in errors:
        st.code(e)
    st.stop()

run = doc["run"]
st.caption(
    f"Protocolo `{run['protocol_id']}` | commit `{run['git_commit'][:10]}` | run `{run['run_id']}` | "
    f"{run['created_at'][:19]}Z | Python {run['environment']['python']} | "
    f"{run['environment']['cpu_model']} ({run['environment']['cpu_count']} vCPU)"
)
st.warning(
    "Uma execucao em runner compartilhado. A BKS e a melhor solucao publicada, nao otimo comprovado. "
    "O QUBO usa simulated annealing classico: nenhum solver quantico foi executado."
)

inst_id = st.sidebar.selectbox("Instancia", view.instance_ids(doc))
st.sidebar.markdown("**Fonte dos dados**")
for i in doc["instances"]:
    if i["instance_id"] == inst_id:
        st.sidebar.caption(f"{i['source']['license']} | {i['source']['nature']}\n\nSHA-256 `{i['source']['sha256'][:16]}...`")
bks = view.bks_of(doc, inst_id)
if bks:
    st.sidebar.metric("BKS publicada", bks["cost"], help=f"tipo: {bks['kind']}")

rows = view.summary_rows(doc, inst_id)
st.subheader(f"Resultados por solver - {inst_id}")
st.dataframe(pd.DataFrame(rows) if HAS_PLOTLY else rows, use_container_width=True, hide_index=True)

if HAS_PLOTLY and rows:
    frame = pd.DataFrame(rows).dropna(subset=["melhor_custo"])
    if not frame.empty:
        fig = go.Figure(go.Bar(x=frame["solver"], y=frame["melhor_custo"],
                               text=[f"{v:g}" for v in frame["melhor_custo"]], textposition="outside"))
        if bks:
            fig.add_hline(y=bks["cost"], line_dash="dash", annotation_text="BKS")
        fig.update_layout(title="Melhor custo viavel por solver", yaxis_title="custo", height=420)
        st.plotly_chart(fig, use_container_width=True)

solvers_with_routes = sorted({r["solver_id"] for r in doc["runs"]
                              if r["instance_id"] == inst_id and r["feasible"] and r.get("routes")})
if solvers_with_routes:
    st.subheader("Rotas da melhor execucao viavel")
    sid = st.selectbox("Solver", solvers_with_routes)
    routes = view.best_routes(doc, inst_id, sid)
    st.write(f"{len(routes)} rotas.")
    st.json({f"rota {k + 1}": r for k, r in enumerate(routes)}, expanded=False)

st.subheader("Limitacoes registradas")
for lim in doc["limitations"]:
    st.markdown(f"- {lim}")

with st.expander("Protocolo e ambiente"):
    st.json({"protocol": doc["protocol"], "versions": run["versions"], "environment": run["environment"]},
            expanded=False)
