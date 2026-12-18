"""Fixtures mínimas congeladas para o experimento IQM-01."""
from tests.s04_fixtures import F1, make_cvrp

F0 = make_cvrp(
    "F0-n2-K1-asym",
    [[0, 4, 6], [5, 0, 2], [4, 3, 0]],
    (0, 2, 3), 7, 1,
)
