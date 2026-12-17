"""E2-B: o caminho padrao do MVP usa o pipeline validado; o motor legado so com --legacy."""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from data_layer.adapters import instance_from_matrix  # noqa: E402
from data_layer.instance import Nature  # noqa: E402
from simulation.simulate_fleet import FleetSimulator  # noqa: E402


def test_padrao_do_mvp_e_o_pipeline_decomposto_verificado():
    res = FleetSimulator(seed=42).run(num_reads=100, use_dwave=False)
    opt = res["optimizer"]
    assert opt["solver"].startswith("Decomposed QUBO + classical SA")
    assert opt["feasible_verified"] is True
    visited = sorted(n for r in opt["routes"] for n in r)
    assert visited == list(range(1, len(visited) + 1))      # cobertura exata


def test_legado_so_por_pedido_explicito_e_rotulado():
    res = FleetSimulator(seed=42).run(num_reads=20, use_dwave=False, legacy=True)
    assert res["optimizer"]["solver"].startswith("LEGACY")


def test_cli_aceita_builtin_e_legacy():
    for flag in ("--builtin", "--legacy"):
        out = subprocess.run([sys.executable, "run_mvp.py", flag], cwd=ROOT,
                             capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
    assert "LEGACY" in out.stdout


def test_adaptador_declara_proveniencia_nao_verificada():
    inst = instance_from_matrix([[0, 1], [1, 0]], [0, 2], 5, instance_id="x", source_label="amostra")
    assert inst.provenance.nature is Nature.UNVERIFIED and len(inst.provenance.sha256) == 64
    assert inst.best_known is None and not inst.bks_comparable
