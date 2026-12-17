#!/usr/bin/env bash
# HLQ-GPU-POC-01: roda DENTRO do container nvidia/cuopt (chamado pelo startup-script da VM).
# Diretorio de trabalho: raiz do repositorio. Saidas em ./artifacts.
set -uo pipefail
mkdir -p artifacts

# 1) Python do container que enxerga cuOpt + cuDF
PY=""
for cand in python python3 /opt/conda/bin/python /usr/bin/python3; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import cuopt.routing, cudf" >/dev/null 2>&1; then
    PY="$cand"; break
  fi
done
if [ -z "$PY" ]; then
  echo "ERRO: nenhum Python do container importa cuopt.routing e cudf" | tee artifacts/preflight_error.txt
  exit 10
fi
echo "python=$PY ($($PY --version 2>&1))" | tee artifacts/python.txt

# 2) dependencias minimas do benchmark (sem QUBO/neal: nao usados nestes protocolos)
$PY -m pip --version >/dev/null 2>&1 || $PY -m ensurepip --upgrade >/dev/null 2>&1
if ! $PY -m pip install --quiet vrplib pyvrp numpy; then
  $PY -m pip install --quiet --break-system-packages vrplib pyvrp numpy
fi
$PY -c "import vrplib, pyvrp, numpy" || { echo "ERRO: dependencias do benchmark" | tee artifacts/preflight_error.txt; exit 11; }

# 3) fumaca minima do cuOpt (falha rapido, antes de gastar tempo de GPU)
$PY - <<'PYEOF' || { echo "ERRO: fumaca do cuOpt" | tee artifacts/preflight_error.txt; exit 12; }
import cudf, numpy as np
from cuopt import routing
dm = routing.DataModel(3, 1, 2)
dm.add_cost_matrix(cudf.DataFrame(np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]], dtype=np.float32)))
dm.set_order_locations(cudf.Series(np.array([1, 2], dtype=np.int32)))
s = routing.SolverSettings(); s.set_time_limit(1.0)
sol = routing.Solve(dm, s)
assert int(sol.get_status()) == 0, sol.get_status()
print("fumaca cuOpt ok; rota:", sol.get_route().to_pandas().to_dict("records"))
PYEOF

# 4) pacotes (para registrar versoes no JSON) e protocolos pre-registrados
$PY -m pip list 2>/dev/null | grep -i -E "^(cuopt|cudf|libcuopt|numpy|vrplib|pyvrp)" > artifacts/pip_versions.txt || true
rc=0
$PY benchmark.py --protocol benchmarks/protocol_gpu_cuopt_trackA.json \
  --out artifacts/gpu_cuopt_trackA_full.json --best-out artifacts/gpu_cuopt_trackA_results.json || rc=$?
$PY benchmark.py --protocol benchmarks/protocol_gpu_cuopt_trackB.json \
  --out artifacts/gpu_cuopt_trackB_full.json --best-out artifacts/gpu_cuopt_trackB_results.json || rc=$?
exit "$rc"
