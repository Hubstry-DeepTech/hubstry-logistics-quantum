"""HLQ-GPU-POC-01: notebook Brev/Colab (stdlib; roda sem GPU, numpy ou pandas)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

NOTEBOOK = ROOT / "experiments" / "cuopt" / "hlq_cuopt_benchmark.ipynb"


def _nb():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def test_notebook_estrutura_instrucoes_no_topo_e_sem_saidas():
    nb = _nb()
    assert nb["nbformat"] == 4
    first = "".join(nb["cells"][0]["source"])
    assert nb["cells"][0]["cell_type"] == "markdown"
    assert "Brev" in first and "Colab" in first
    assert first.index("Brev") < first.index("Colab")  # Brev e o principal
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert c["outputs"] == [] and c["execution_count"] is None


def test_notebook_codigo_compila_e_cobre_o_fluxo():
    nb = _nb()
    code = [("".join(c["source"])) for c in nb["cells"] if c["cell_type"] == "code"]
    for i, src in enumerate(code):
        compile(src, f"celula-{i}", "exec")  # sem magics: compila como Python puro
    allsrc = "\n".join(code)
    for needle in ("git\", \"clone", "benchmark.py", "protocol_gpu_cuopt_trackA.json", "protocol_gpu_cuopt_trackB.json",
                   "contract.validate", "hlq_cuopt_results.zip", "cuopt-cu12", "nvidia-smi"):
        assert needle in allsrc, needle
    # sem credenciais embutidas
    for bad in ("BEGIN PRIVATE KEY", "AIza", "ghp_", "AKIA", "api_key", "token ="):
        assert bad not in allsrc


def test_notebook_esta_em_dia_com_o_gerador():
    sys.path.insert(0, str(ROOT / "tools"))
    import build_cuopt_notebook as b
    nb = b.build()
    for i, c in enumerate(nb["cells"]):
        c["id"] = f"hlq-{i:02d}"
    assert nb == _nb(), "rode: python tools/build_cuopt_notebook.py"


def test_nao_ha_vestigios_da_gcp():
    assert not (ROOT / "tools" / "gcp").exists()
    doc = (ROOT / "docs" / "validation" / "GPU_CUOPT_POC.md").read_text(encoding="utf-8")
    for bad in ("gcloud", "g2-standard", "NVIDIA_L4_GPUS", "Cloud Shell"):
        assert bad not in doc
