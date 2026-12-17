"""E2-B: decomposicao capacitada, QUBO por cluster + SA, verificador, contrato e runner."""

import json
import math
import os
import random
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core_layer import baselines  # noqa: E402
from core_layer.decomposition import METHODS, cluster_customers, subinstance  # noqa: E402
from core_layer.pipeline import solve_decomposed  # noqa: E402
from core_layer.qubo_cvrp import build_cvrp_qubo, decode_strict  # noqa: E402
from core_layer.qubo_sa import sample_internal, sample_qubo  # noqa: E402
from core_layer.verifier import verify_solution  # noqa: E402
from data_layer import ProblemInstance, ProblemType  # noqa: E402
from data_layer.instance import BestKnown, BestKnownKind, InstanceError  # noqa: E402
from hlq_bench import contract  # noqa: E402
from s04_fixtures import CONV, F1, PROV  # noqa: E402


def synth(n=14, cap=40, seed=3):
    rng = random.Random(seed)
    pts = [(50, 50)] + [(rng.randint(0, 100), rng.randint(0, 100)) for _ in range(n)]
    dem = [0] + [rng.randint(1, 15) for _ in range(n)]
    mat = tuple(tuple(int(math.floor(math.dist(a, b) + 0.5)) for b in pts) for a in pts)
    return ProblemInstance(
        instance_id=f"synth{n}", problem_type=ProblemType.CVRP, depot=0, demands=tuple(dem),
        capacity=cap, coordinates=tuple(pts), coordinate_system="euclidean", matrix=mat,
        cost_convention=CONV, provenance=PROV,
        best_known=BestKnown(1.0, BestKnownKind.BKS, "fixture"),
    )


# ------------------------------------------------------------ decomposicao
@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("max_size", [3, 6, 8])
def test_clusters_particionam_e_respeitam_capacidade_e_tamanho(method, max_size):
    inst = synth()
    for seed in (0, 1, 2):
        cl = cluster_customers(inst, method, max_size=max_size, seed=seed)
        flat = sorted(c for k in cl for c in k)
        assert flat == sorted(inst.customers)              # particao exata
        for k in cl:
            assert 1 <= len(k) <= max_size
            assert sum(inst.demands[c] for c in k) <= inst.capacity


def test_seeded_growth_e_deterministico_e_sweep_exige_coordenadas():
    inst = synth()
    assert cluster_customers(inst, "seeded_growth", max_size=6) == cluster_customers(inst, "seeded_growth", max_size=6, seed=9)
    bare = ProblemInstance(
        instance_id="b", problem_type=ProblemType.CVRP, depot=0, demands=inst.demands, capacity=40,
        matrix=inst.matrix, cost_convention=CONV, provenance=PROV)
    with pytest.raises(InstanceError):
        cluster_customers(bare, "sweep")
    with pytest.raises(ValueError):
        cluster_customers(inst, "inexistente")


def test_subinstance_preserva_custos_e_demandas():
    inst = synth()
    sub = subinstance(inst, [3, 5, 7])
    assert sub.n_nodes == 4 and sub.num_vehicles == 1 and sub.best_known is None
    assert sub.matrix[1][2] == inst.matrix[3][5] and sub.matrix[0][3] == inst.matrix[0][7]
    assert sub.demands == (0, inst.demands[3], inst.demands[5], inst.demands[7])


# ------------------------------------------------------------ amostrador / QUBO
def test_sa_interno_encontra_o_otimo_validado_do_f1():
    """F1 tem otimo 12 (validado por enumeracao no S04); o SA classico deve alcanca-lo."""
    q = build_cvrp_qubo(F1)
    best = min(sample_internal(q, num_reads=40, num_sweeps=400, seed=1), key=lambda s: s.energy)
    dec = decode_strict(q, best.x)
    assert dec.routes == ((1, 2, 3),) and best.energy == pytest.approx(12.0)


def test_sampler_neal_equivale_quando_instalado():
    pytest.importorskip("neal")
    q = build_cvrp_qubo(F1)
    best = min(sample_qubo(q, sampler="neal", num_reads=50, num_sweeps=500, seed=1), key=lambda s: s.energy)
    assert best.energy == pytest.approx(12.0)
    with pytest.raises(ValueError):
        sample_qubo(q, sampler="qpu")


# ------------------------------------------------------------ pipeline
@pytest.mark.parametrize("seq", ["exact", "nn"])
def test_pipeline_sequenciadores_deterministicos_sao_viaveis(seq):
    inst = synth()
    res = solve_decomposed(inst, max_cluster_size=6, sequencer=seq, seed=1)
    assert res.feasible and verify_solution(inst, res.routes).ok
    assert res.cost == verify_solution(inst, res.routes).cost


def test_pipeline_qubo_sa_viavel_no_mvp_pequeno_e_exato_nao_perde_para_nn():
    inst = synth(n=8, cap=40)
    res = solve_decomposed(inst, max_cluster_size=4, sequencer="qubo_sa", sampler="internal",
                           num_reads=60, num_sweeps=300, seed=1)
    assert res.feasible, res.violations
    ex = solve_decomposed(inst, max_cluster_size=4, sequencer="exact", seed=1)
    nn = solve_decomposed(inst, max_cluster_size=4, sequencer="nn", seed=1)
    assert ex.cost <= nn.cost                      # mesmo agrupamento: exato e o limite
    assert ex.cost <= res.cost                     # QUBO+SA nao pode vencer o exato nos mesmos clusters
    assert all(c.n_feasible_reads >= 1 for c in res.clusters)


def test_pipeline_nao_repara_cluster_sem_amostra_viavel():
    inst = synth(n=8, cap=40)
    res = solve_decomposed(inst, max_cluster_size=4, sequencer="qubo_sa", sampler="internal",
                           num_reads=1, num_sweeps=1, seed=1)   # orcamento insuficiente
    if not res.feasible:
        assert any("nenhuma amostra viavel" in v for v in res.violations)
        assert any(not c.ok for c in res.clusters)


# ------------------------------------------------------------ baselines
def test_greedy_viavel_e_deterministico():
    inst = synth()
    a, b = baselines.greedy_nn(inst), baselines.greedy_nn(inst)
    assert a["routes"] == b["routes"] and verify_solution(inst, a["routes"]).ok


def test_ortools_pyvrp_cpsat_quando_instalados():
    pytest.importorskip("ortools")
    inst = synth(n=10)
    for r in (baselines.ortools_routing(inst, 1), baselines.cpsat_solve(inst, 5)):
        assert verify_solution(inst, r["routes"]).ok
    try:
        import pyvrp  # noqa: F401
    except ImportError:
        pytest.skip("pyvrp ausente")
    r = baselines.pyvrp_solve(inst, 1, seed=1)
    ver = verify_solution(inst, r["routes"])
    assert ver.ok and ver.cost == r["meta"]["pyvrp_cost"]     # mesmo custo que o PyVRP calcula


# ------------------------------------------------------------ contrato + runner
def _loader_for(inst):
    def load(protocol):
        rec = {
            "instance_id": inst.instance_id, "track": "A", "n_customers": len(inst.customers),
            "capacity": inst.capacity, "matrix_origin": "original", "rounding": "nint",
            "source": {"url": "file:fixture", "sha256": "c" * 64, "license": "fixture",
                       "nature": "sintetica", "version": "1"},
            "best_known": {"cost": 1.0, "kind": "BKS", "source": "fixture", "sha256": "d" * 64, "n_routes": 3},
        }
        return [inst], [rec], {inst.instance_id: 3}
    return load


def test_runner_gera_documento_no_contrato_e_registra_inviaveis(tmp_path):
    from hlq_bench import runner

    inst = synth(n=7, cap=40)
    protocol = {
        "protocol_id": "teste", "track": "A", "instances": [], "seeds": [1, 2],
        "solvers": [
            {"id": "greedy", "group": "baseline", "kind": "greedy_nn", "seeds": "single"},
            {"id": "seq_exact", "group": "ablation", "kind": "decomposed", "cluster_method": "seeded_growth",
             "max_cluster_size": 4, "sequencer": "exact", "seeds": "single"},
            {"id": "qubo_pobre", "group": "qubo_decomposed", "kind": "decomposed", "cluster_method": "seeded_growth",
             "max_cluster_size": 4, "sequencer": "qubo_sa", "sampler": "internal",
             "num_reads": 1, "num_sweeps": 1, "seeds": "all"},
            {"id": "quebrado", "group": "baseline", "kind": "inexistente", "seeds": "single"},
        ],
    }
    ppath = tmp_path / "p.json"
    ppath.write_text(json.dumps(protocol))
    doc = runner.run_protocol(protocol, ppath, tmp_path / "out.json", loader=_loader_for(inst))
    assert contract.validate(doc) == []
    by = {(r["solver_id"], r["seed"]): r for r in doc["runs"]}
    assert by[("greedy", 1)]["feasible"] and by[("greedy", 1)]["cost"] is not None
    assert by[("quebrado", 1)]["status"] == "error" and not by[("quebrado", 1)]["feasible"]
    for r in doc["runs"]:                       # inviavel nunca carrega custo/gap
        if not r["feasible"]:
            assert r["cost"] is None and r["gap_vs_bks_pct"] is None
    assert {a["solver_id"] for a in doc["aggregates"]} == {"greedy", "seq_exact", "qubo_pobre", "quebrado"}
    assert doc["limitations"] and doc["run"]["protocol_id"] == "teste"


def test_contrato_rejeita_documento_invalido():
    assert contract.validate({}) != []
    bad = {"schema": "x"}
    assert contract.validate(bad)
    from hlq_bench.contract import aggregate

    rows = [{"instance_id": "i", "solver_id": "s", "group": "g", "seed": 1, "status": "ok",
             "time_s": 1.0, "feasible": True, "violations": [], "cost": 10.0, "n_routes": 2,
             "gap_vs_bks_pct": 5.0, "meta": {}},
            {"instance_id": "i", "solver_id": "s", "group": "g", "seed": 2, "status": "infeasible",
             "time_s": 2.0, "feasible": False, "violations": ["x"], "cost": None, "n_routes": None,
             "gap_vs_bks_pct": None, "meta": {}}]
    agg = aggregate(rows)[0]
    assert agg["n_runs"] == 2 and agg["n_feasible"] == 1 and agg["feasible_rate"] == 0.5
    assert agg["best_cost"] == 10.0 and agg["mean_gap_pct"] == 5.0 and agg["mean_time_s"] == 1.5


def test_protocolo_e2b_e_consistente_com_o_registro_de_dados():
    from data_layer.sources import OFFICIAL_CVRPLIB_BY_KEY

    proto = json.load(open(os.path.join(ROOT, "benchmarks", "protocol_e2b.json")))
    assert proto["track"] == "A" and len(proto["seeds"]) == 5
    for spec in proto["instances"]:
        assert spec["vrp"] in OFFICIAL_CVRPLIB_BY_KEY and spec["sol"] in OFFICIAL_CVRPLIB_BY_KEY
    ids = [s["id"] for s in proto["solvers"]]
    assert len(ids) == len(set(ids))
    sens = json.load(open(os.path.join(ROOT, "benchmarks", "protocol_e2b_sensitivity.json")))
    assert sens["track"] == "A" and "POS-HOC" in sens["description"]
    assert all(s["group"] == "sensitivity" for s in sens["solvers"])
    assert {s["group"] for s in proto["solvers"]} >= {"baseline", "exact", "qubo_decomposed", "ablation"}


# ------------------------------------------------------------ adaptador do dashboard
def _mini_doc(tmp_path):
    from hlq_bench import runner

    inst = synth(n=7, cap=40)
    protocol = {"protocol_id": "mini", "track": "A", "instances": [], "seeds": [1], "solvers": [
        {"id": "greedy", "group": "baseline", "kind": "greedy_nn", "seeds": "single"}]}
    ppath = tmp_path / "p.json"
    ppath.write_text(json.dumps(protocol))
    return runner.run_protocol(protocol, ppath, tmp_path / "o.json", loader=_loader_for(inst))


def test_dashboard_view_le_contrato_e_nao_tem_dado_de_reserva(tmp_path):
    from hlq_bench import dashboard_view as dv

    doc = _mini_doc(tmp_path)
    good = tmp_path / "ok.json"
    good.write_text(json.dumps(doc))
    loaded, errors = dv.load_results(good)
    assert errors == [] and loaded["schema"] == contract.SCHEMA
    rows = dv.summary_rows(loaded, "synth7")
    assert rows[0]["solver"] == "greedy" and rows[0]["viaveis"] == 1
    assert dv.best_routes(loaded, "synth7", "greedy")
    assert dv.bks_of(loaded, "synth7")["kind"] == "BKS"

    none, errs = dv.load_results(tmp_path / "ausente.json")
    assert none is None and "ausente" in errs[0]
    legacy = tmp_path / "legacy.json"                    # formato legado nao e aceito
    legacy.write_text(json.dumps({"version": "0.3.0", "results": []}))
    none, errs = dv.load_results(legacy)
    assert none is None and errs
    broken = tmp_path / "broken.json"
    broken.write_text("{nao e json")
    assert dv.load_results(broken)[0] is None


def test_pipeline_sem_termo_de_capacidade_continua_verificado_pela_capacidade():
    """capacity_in_qubo=False: a decomposicao garante a carga e o verificador confirma."""
    inst = synth(n=12, cap=60, seed=5)
    res = solve_decomposed(inst, max_cluster_size=5, sequencer="qubo_sa", sampler="internal",
                           num_reads=40, num_sweeps=200, seed=2, capacity_in_qubo=False)
    assert res.config["capacity_in_qubo"] is False
    full = solve_decomposed(inst, max_cluster_size=5, sequencer="qubo_sa", sampler="internal",
                            num_reads=1, num_sweeps=1, seed=2, capacity_in_qubo=True)
    assert max(c.n_variables for c in res.clusters) < max(c.n_variables for c in full.clusters)
    if res.feasible:
        assert verify_solution(inst, res.routes).ok
