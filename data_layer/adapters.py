"""
Adaptadores (stdlib): dados locais do MVP -> ProblemInstance rastreavel.

A amostra local (data/porto_taxi_sample.csv) tem proveniencia NAO verificada;
a Provenance gerada declara isso e traz o SHA-256 do conteudo efetivamente usado
(matriz + demandas + capacidade), nao de um arquivo oficial.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Sequence

from .instance import (
    CostConvention,
    MatrixOrigin,
    Nature,
    ProblemInstance,
    ProblemType,
    Provenance,
)


def instance_from_matrix(
    matrix: Sequence[Sequence[float]],
    demands: Sequence[float],
    capacity: float,
    *,
    instance_id: str,
    source_label: str,
    url: str = "local:data/porto_taxi_sample.csv",
    distance_type: str = "HAVERSINE_KM",
) -> ProblemInstance:
    payload = json.dumps(
        {"matrix": [list(r) for r in matrix], "demands": list(demands), "capacity": capacity},
        sort_keys=True,
    ).encode("utf-8")
    prov = Provenance(
        source_name=source_label,
        url=url,
        version="local",
        license="CC BY-NC-SA 4.0 (amostra do projeto; proveniencia nao verificada)",
        sha256=hashlib.sha256(payload).hexdigest(),
        nature=Nature.UNVERIFIED,
        retrieved_at=date.today().isoformat(),
    )
    return ProblemInstance(
        instance_id=instance_id,
        problem_type=ProblemType.CVRP,
        depot=0,
        demands=tuple(demands),
        capacity=capacity,
        matrix=tuple(tuple(float(v) for v in row) for row in matrix),
        cost_convention=CostConvention(MatrixOrigin.HAVERSINE, distance_type, "none", "min_total_distance"),
        provenance=prov,
    )
