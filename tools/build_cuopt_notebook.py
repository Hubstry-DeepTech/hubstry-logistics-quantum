#!/usr/bin/env python3
"""Gera experiments/cuopt/hlq_cuopt_benchmark.ipynb (HLQ-GPU-POC-01).

O notebook e o artefato versionado; este gerador existe para mante-lo legivel e
sem saidas. Uso: python tools/build_cuopt_notebook.py
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "experiments" / "cuopt" / "hlq_cuopt_benchmark.ipynb"

INTRO = """# HLQ-GPU-POC-01 — benchmark NVIDIA cuOpt (GPU)

Roda o **cuOpt** (solver clássico acelerado por GPU) nas mesmas instâncias da Trilha A (A-n32-k5, P-n16-k8, X-n101-k25) e da Trilha B (OSM + OSRM, demandas sintéticas), com o **mesmo verificador independente**, as mesmas métricas e o contrato `hlq.benchmark-results/1`. Ao final grava os JSONs e um `.zip` para download.

> **Escopo.** Prova de conceito. Não é quântico (sem QAOA, sem D-Wave), não indica vantagem quântica e não altera o TRL proposto. Tempos de GPU não são comparáveis aos do GitHub Actions. Nenhuma credencial é necessária ou deve ser colada neste notebook.

## Como usar no NVIDIA Brev (principal)

1. Entre em <https://brev.nvidia.com> com a sua conta. Use **somente os créditos do Brev**; não contrate nada além deles.
2. Crie uma instância com **1 GPU NVIDIA** de compute capability ≥ 7.0 (por exemplo L4, T4 ou A10G) com **JupyterLab**. Prefira o tipo mais barato disponível.
3. Abra o notebook, de um destes modos:
   - no JupyterLab da instância, abra um Terminal e rode `git clone https://github.com/Hubstry-DeepTech/hubstry-logistics-quantum.git`; depois abra `experiments/cuopt/hlq_cuopt_benchmark.ipynb`; ou
   - crie um *Launchable* apontando para a URL pública deste notebook no GitHub e faça o deploy.
4. Execute **Run All** (≈ 35–50 min, estimativa sem medição). A última célula lista os arquivos; baixe o `.zip` pelo navegador de arquivos do JupyterLab (botão direito → Download).
5. **Pare ou apague a instância** no Brev ao terminar, para não gastar créditos à toa.

## Como usar no Google Colab (alternativa)

1. Abra o notebook no Colab: <https://colab.research.google.com/github/Hubstry-DeepTech/hubstry-logistics-quantum/blob/gpu-poc/cuopt/experiments/cuopt/hlq_cuopt_benchmark.ipynb> (troque `gpu-poc/cuopt` pelo branch/SHA desejado).
2. *Ambiente de execução → Alterar o tipo de ambiente de execução → GPU* (a T4 gratuita serve; GPUs Pascal como a P100 **não** servem).
3. *Ambiente de execução → Executar tudo*. Se o Colab pedir para reiniciar a sessão após a instalação, reinicie e execute tudo de novo. O `.zip` é baixado automaticamente no fim.
4. Sessões gratuitas podem ser interrompidas por inatividade ou limite de uso; a execução completa precisa de ≈ 35–50 min seguidos.

## Requisitos e limites

- Python ≥ 3.11 e GPU NVIDIA visível por `nvidia-smi` (a célula 2 confere e para com mensagem clara).
- O cuOpt vem do pacote `cuopt-cu12` (PyPI), versão fixada abaixo. O container oficial `nvidia/cuopt` também serve: se o notebook roda dentro dele, a instalação do cuOpt é pulada.
- O repositório é clonado de URL pública (sem credenciais). Para reproduzir exatamente, fixe um SHA em `REPO_REF`.
- cuOpt não expõe semente: as "sementes" do protocolo são **repetições**, sem garantia de determinismo.
- Nada aqui foi executado em GPU pelo autor do PR: a API foi escrita a partir do código-fonte do cuOpt e testada só com módulos falsos. A célula de fumaça falha rápido se algo divergir.
"""

CELLS = [
    ("markdown", INTRO),
    ("code", '''# 1) Parametros (edite so se precisar)
REPO_URL = "https://github.com/Hubstry-DeepTech/hubstry-logistics-quantum.git"
REPO_REF = "gpu-poc/cuopt"          # depois do merge: "main" ou um SHA para reproducao exata
WORKDIR = "hlq-gpu-poc"              # pasta do clone (relativa ao diretorio atual)
CUOPT_SPEC = "cuopt-cu12==26.10.*"   # mesma serie do container nvidia/cuopt:26.10.1-cu12
PROTOCOLS = {
    "A": "benchmarks/protocol_gpu_cuopt_trackA.json",
    "B": "benchmarks/protocol_gpu_cuopt_trackB.json",
}
'''),
    ("code", '''# 2) Ambiente: Python, GPU e plataforma
import os, platform, shutil, subprocess, sys

def sh(cmd, check=True, cwd=None, env=None):
    """Roda um comando mostrando a saida em tempo real."""
    print("$", cmd if isinstance(cmd, str) else " ".join(cmd), flush=True)
    r = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=cwd, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(r.stdout, end="", flush=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"comando falhou (rc={r.returncode})")
    return r

assert sys.version_info >= (3, 11), f"Python >= 3.11 requerido (atual: {platform.python_version()})"
assert shutil.which("nvidia-smi"), "nvidia-smi nao encontrado: ative uma GPU NVIDIA (Colab: Ambiente de execucao > GPU)."
smi = sh("nvidia-smi --query-gpu=name,driver_version,memory.total,compute_cap --format=csv,noheader")
cc = float(smi.stdout.strip().splitlines()[0].split(",")[-1])
assert cc >= 7.0, f"GPU com compute capability {cc} < 7.0 nao e suportada pelo cuOpt"
PLATFORM = "google-colab" if "google.colab" in sys.modules else "nvidia-brev-ou-outro"
print("plataforma:", PLATFORM, "| python", platform.python_version())
'''),
    ("code", '''# 3) Clona o repositorio publico (sem credenciais) no ref escolhido
if not os.path.isdir(os.path.join(WORKDIR, ".git")):
    sh(["git", "clone", "--quiet", REPO_URL, WORKDIR])
sh(["git", "fetch", "--quiet", "origin"], cwd=WORKDIR)
sh(["git", "checkout", "--quiet", REPO_REF], cwd=WORKDIR)
sh(["git", "pull", "--quiet", "--ff-only", "origin", REPO_REF], cwd=WORKDIR, check=False)  # falha inofensiva em SHA
COMMIT = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=WORKDIR, text=True).strip()
print("commit:", COMMIT)
REPO = os.path.abspath(WORKDIR)
'''),
    ("code", '''# 4) Instala o necessario (pula o cuOpt se ja existir, p.ex. dentro do container nvidia/cuopt)
def importa(mod):
    return subprocess.run([sys.executable, "-c", f"import {mod}"], capture_output=True).returncode == 0

if not (importa("cuopt.routing") and importa("cudf")):
    sh([sys.executable, "-m", "pip", "install", "--quiet", CUOPT_SPEC])
sh([sys.executable, "-m", "pip", "install", "--quiet", "vrplib", "pyvrp", "numpy"])
assert importa("cuopt.routing") and importa("cudf"), (
    "cuopt/cudf nao importam. No Colab, reinicie a sessao (Ambiente de execucao > Reiniciar sessao) e execute tudo de novo.")
vers = sh([sys.executable, "-m", "pip", "list", "--format=freeze"], check=False).stdout
STACK = "; ".join(l for l in vers.splitlines() if l.split("==")[0].lower().startswith(("cuopt", "cudf", "libcuopt")))
print("pilha:", STACK)
'''),
    ("code", '''# 5) Fumaca do cuOpt (falha rapido, antes dos protocolos)
SMOKE = """
import cudf, numpy as np
from cuopt import routing
dm = routing.DataModel(3, 1, 2)
dm.add_cost_matrix(cudf.DataFrame(np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]], dtype=np.float32)))
dm.set_order_locations(cudf.Series(np.array([1, 2], dtype=np.int32)))
s = routing.SolverSettings(); s.set_time_limit(1.0)
sol = routing.Solve(dm, s)
assert int(sol.get_status()) == 0, sol.get_status()
print("fumaca cuOpt ok:", sol.get_route().to_pandas().to_dict("records"))
"""
sh([sys.executable, "-c", SMOKE])
'''),
    ("code", '''# 6) Roda os protocolos pre-registrados (Trilha A e B) - ~35-50 min
os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
env = dict(os.environ, HLQ_GIT_COMMIT=COMMIT, HLQ_SOFTWARE_STACK=STACK or "cuopt (versao nao detectada)",
           HLQ_COMPUTE_PLATFORM=f"{PLATFORM}; GPU: {smi.stdout.strip().splitlines()[0]}")
rcs = {}
for track, proto in PROTOCOLS.items():
    out = f"artifacts/gpu_cuopt_track{track}_full.json"
    best = f"artifacts/gpu_cuopt_track{track}_results.json"
    r = sh([sys.executable, "benchmark.py", "--protocol", proto, "--out", out, "--best-out", best],
           check=False, cwd=REPO, env=env)
    rcs[track] = r.returncode
print("codigos de saida:", rcs)
'''),
    ("code", '''# 7) Valida contra o contrato hlq.benchmark-results/1 e mostra o resumo
import json
sys.path.insert(0, REPO)
from hlq_bench import contract

for track in PROTOCOLS:
    for kind in ("full", "results"):
        path = os.path.join(REPO, f"artifacts/gpu_cuopt_track{track}_{kind}.json")
        if not os.path.exists(path):
            print(f"AUSENTE: {path} (veja o log da celula 6)")
            continue
        doc = json.load(open(path, encoding="utf-8"))
        errs = contract.validate(doc)
        print(f"Trilha {track} [{kind}]:", "contrato OK" if not errs else errs[:5])
    full = os.path.join(REPO, f"artifacts/gpu_cuopt_track{track}_full.json")
    if os.path.exists(full):
        sh([sys.executable, "tools/e2b_summary.py", full], check=False, cwd=REPO)
'''),
    ("code", '''# 8) Empacota e oferece o download (JSONs + log de ambiente)
import json, zipfile, datetime
meta = {"commit": COMMIT, "repo_ref": REPO_REF, "plataforma": PLATFORM, "pilha": STACK,
        "gpu": smi.stdout.strip(), "gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat()}
json.dump(meta, open(os.path.join(REPO, "artifacts", "notebook_meta.json"), "w"), indent=1)
ZIP = os.path.join(REPO, "artifacts", "hlq_cuopt_results.zip")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(os.listdir(os.path.join(REPO, "artifacts"))):
        if name.endswith(".json"):
            z.write(os.path.join(REPO, "artifacts", name), name)
print("arquivo para download:", ZIP)
try:  # Colab
    from google.colab import files
    files.download(ZIP)
except ImportError:  # Brev/JupyterLab: baixe pelo navegador de arquivos
    print("Brev/JupyterLab: use o navegador de arquivos (botao direito > Download).")
print("LEMBRETE: pare ou apague a instancia do Brev (ou encerre a sessao do Colab) para nao gastar creditos.")
'''),
]


def build() -> dict:
    cells = []
    for kind, src in CELLS:
        lines = src.splitlines(keepends=True)
        if kind == "markdown":
            cells.append({"cell_type": "markdown", "metadata": {}, "source": lines})
        else:
            cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                          "source": lines})
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "T4"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    nb = build()
    for i, c in enumerate(nb["cells"]):
        c["id"] = f"hlq-{i:02d}"
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("escrito:", OUT)
