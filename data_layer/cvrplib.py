"""
Leitor CVRPLIB (Trilha A) sobre o pacote ``vrplib``.

Preserva do arquivo original: matriz (explicita ou calculada a partir das
coordenadas), convencao de arredondamento, capacidade, demanda, deposito e,
para VRPTW (formato Solomon), janelas de tempo e tempos de servico.

Convencoes (registradas em CostConvention):
  * EUC_2D  -> distancia euclidiana arredondada ao inteiro mais proximo
               (convencao TSPLIB/CVRPLIB "nint", usada nas instancias X).
               O ``vrplib`` devolve a distancia sem arredondar; o
               arredondamento e aplicado aqui, de forma explicita e registrada.
  * CEIL_2D / FLOOR_2D / EXACT_2D -> como devolvido pelo vrplib.
  * EXPLICIT -> matriz do arquivo, sem alteracao.
  * Solomon  -> euclidiana sem arredondamento (nenhuma convencao e imposta
               pelo arquivo; BKS de VRPTW deve declarar a sua).

BKS e "otimo comprovado" sao tipos distintos (BestKnownKind). Ler um arquivo
.sol produz BKS; "otimo comprovado" exige citar a fonte da prova.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Mapping, Optional

from .instance import (
    BestKnown,
    BestKnownKind,
    CostConvention,
    InstanceError,
    MatrixOrigin,
    ProblemInstance,
    ProblemType,
    Provenance,
)


def _require_vrplib():
    try:
        import vrplib  # noqa: WPS433
        import numpy  # noqa: F401,WPS433
    except ImportError as exc:  # pragma: no cover - mensagem de uso
        raise ImportError(
            "O leitor CVRPLIB requer 'vrplib' e 'numpy' "
            "(pip install -r requirements-research.txt)"
        ) from exc
    return vrplib


def _nint(x: float) -> int:
    """Arredondamento TSPLIB 'nint' (metade para cima)."""
    return int(math.floor(x + 0.5))


def _to_matrix(arr, rounding: str):
    rows = []
    for row in arr.tolist():
        if rounding == "nint":
            rows.append(tuple(_nint(v) for v in row))
        else:
            rows.append(tuple(float(v) for v in row))
    return tuple(rows)


def read_cvrplib(
    path: str | Path,
    provenance: Provenance,
    *,
    instance_format: str = "vrplib",
    best_known: Optional[BestKnown] = None,
    num_vehicles: Optional[int] = None,
    rounding_override: Optional[str] = None,
) -> ProblemInstance:
    """Le uma instancia CVRPLIB (``vrplib``) ou Solomon (``solomon``).

    ``provenance`` deve descrever o arquivo lido (URL, versao, licenca, SHA-256
    do arquivo). A transformacao de leitura e acrescentada automaticamente.
    """
    vrplib = _require_vrplib()
    path = Path(path)
    raw: Mapping[str, Any] = vrplib.read_instance(
        str(path), instance_format=instance_format, compute_edge_weights=True
    )

    if instance_format == "vrplib":
        ptype_decl = str(raw.get("type", "CVRP")).upper()
        if ptype_decl != "CVRP":
            raise InstanceError(
                f"tipo '{ptype_decl}' nao suportado no formato vrplib (esperado CVRP)"
            )
        if "time_window" in raw or "service_time" in raw:
            # Nunca descartar janelas em silencio.
            raise InstanceError(
                "arquivo vrplib com janelas de tempo: classifique como VRPTW "
                "(nao suportado neste leitor sem tratamento explicito)"
            )
        problem_type = ProblemType.CVRP
        depot_arr = raw.get("depot")
        depot = int(depot_arr[0]) if depot_arr is not None else 0
        ew_type = str(raw.get("edge_weight_type", "EXPLICIT")).upper()
        if rounding_override is not None:
            rounding = rounding_override
        elif ew_type == "EUC_2D":
            rounding = "nint"
        elif ew_type == "CEIL_2D":
            rounding = "ceil"
        elif ew_type == "FLOOR_2D":
            rounding = "floor"
        elif ew_type == "EXACT_2D":
            rounding = "exact_x1000"
        else:
            rounding = "none"
        matrix = _to_matrix(raw["edge_weight"], rounding)
        demands = tuple(float(d) for d in raw["demand"].tolist())
        capacity = float(raw["capacity"])
        coords = tuple(tuple(float(v) for v in c) for c in raw["node_coord"].tolist()) \
            if "node_coord" in raw else None
        time_windows = None
        service_times = None
        distance_type = ew_type
        veh = num_vehicles
    elif instance_format == "solomon":
        problem_type = ProblemType.VRPTW
        depot = 0
        rounding = "none"
        distance_type = "EUC_2D_UNROUNDED"
        matrix = _to_matrix(raw["edge_weight"], rounding)
        demands = tuple(float(d) for d in raw["demand"].tolist())
        capacity = float(raw["capacity"])
        coords = tuple(tuple(float(v) for v in c) for c in raw["node_coord"].tolist())
        time_windows = tuple(tuple(float(v) for v in w) for w in raw["time_window"].tolist())
        service_times = tuple(float(s) for s in raw["service_time"].tolist())
        veh = num_vehicles if num_vehicles is not None else int(raw["vehicles"])
    else:
        raise InstanceError(f"formato desconhecido: {instance_format}")

    step = (
        f"read_cvrplib({instance_format}) via vrplib; arquivo={path.name}; "
        f"edge_weight_type={distance_type}; arredondamento={rounding}; "
        "matriz e demandas preservadas sem alteracao alem do arredondamento declarado"
    )
    return ProblemInstance(
        instance_id=str(raw.get("name", path.stem)),
        problem_type=problem_type,
        depot=depot,
        demands=demands,
        capacity=capacity,
        num_vehicles=veh,
        coordinates=coords,
        coordinate_system="euclidean" if coords is not None else None,
        matrix=matrix,
        time_windows=time_windows,
        service_times=service_times,
        cost_convention=CostConvention(
            matrix_origin=MatrixOrigin.ORIGINAL,
            distance_type=distance_type,
            rounding=rounding,
            objective="min_total_distance",
        ),
        best_known=best_known,
        provenance=provenance.with_transformation(step),
    )


def read_cvrplib_best_known(
    sol_path: str | Path,
    *,
    source: str,
    kind: BestKnownKind = BestKnownKind.BKS,
) -> BestKnown:
    """Le o custo de um arquivo .sol do CVRPLIB.

    Por padrao o valor e tratado como BKS. Para declarar ``otimo_comprovado`` o
    chamador deve passar ``kind=BestKnownKind.PROVEN_OPTIMAL`` e a ``source``
    que cite a prova; um .sol sozinho nao prova otimalidade.
    """
    vrplib = _require_vrplib()
    sol = vrplib.read_solution(str(sol_path))
    if "cost" not in sol:
        raise InstanceError("arquivo .sol sem campo 'Cost'")
    return BestKnown(cost=float(sol["cost"]), kind=kind, source=source)
