"""Instancias minimas e deterministicas usadas nos testes do S04 (escritas para teste)."""

from data_layer import (
    CostConvention,
    MatrixOrigin,
    Nature,
    ProblemInstance,
    ProblemType,
    Provenance,
)

PROV = Provenance(
    source_name="fixture S04 (escrita para teste)",
    url="file:tests/s04_fixtures.py",
    version="1",
    license="CC BY-NC-SA 4.0 (fixture do projeto)",
    sha256="c" * 64,
    nature=Nature.SYNTHETIC,
    retrieved_at="2026-12-17",
)

CONV = CostConvention(MatrixOrigin.ORIGINAL, "EXPLICIT", "none", "min_total_distance")


def make_cvrp(name, matrix, demands, capacity, k):
    return ProblemInstance(
        instance_id=name,
        problem_type=ProblemType.CVRP,
        depot=0,
        demands=tuple(demands),
        capacity=capacity,
        num_vehicles=k,
        matrix=tuple(tuple(r) for r in matrix),
        cost_convention=CONV,
        provenance=PROV,
    )


def make_vrptw(name, matrix, demands, capacity, k, windows, service):
    return ProblemInstance(
        instance_id=name,
        problem_type=ProblemType.VRPTW,
        depot=0,
        demands=tuple(demands),
        capacity=capacity,
        num_vehicles=k,
        matrix=tuple(tuple(r) for r in matrix),
        time_windows=tuple(windows),
        service_times=tuple(service),
        cost_convention=CONV,
        provenance=PROV,
    )


# 3 clientes, 1 veiculo, matriz assimetrica (orientacao importa). C=7 -> P=3.
F1 = make_cvrp(
    "F1-n3-K1-asym",
    [[0, 4, 6, 3], [5, 0, 2, 7], [4, 3, 0, 4], [2, 6, 5, 0]],
    (0, 2, 3, 2), 7, 1,
)
# 2 clientes, 2 veiculos; 4+3 > 5: capacidade impede dividir a rota. P=1.
F2 = make_cvrp(
    "F2-n2-K2-cap-binds",
    [[0, 3, 5], [4, 0, 2], [6, 3, 0]],
    (0, 4, 3), 5, 2,
)
# 2 clientes, 2 veiculos; C=7 permite compartilhar. P=2.
F2B = make_cvrp(
    "F2b-n2-K2-share",
    [[0, 3, 5], [4, 0, 2], [6, 3, 0]],
    (0, 4, 3), 7, 2,
)
# 3 clientes, 2 veiculos, simetrica; so (1,2) e (2,3) cabem juntos. P=2, N=22.
F3 = make_cvrp(
    "F3-n3-K2-sym-N22",
    [[0, 3, 4, 5], [3, 0, 2, 6], [4, 2, 0, 3], [5, 6, 3, 0]],
    (0, 3, 2, 3), 5, 2,
)
