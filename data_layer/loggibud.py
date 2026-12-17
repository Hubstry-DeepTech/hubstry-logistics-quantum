"""
Leitor LoggiBUD (Trilha B) - somente biblioteca padrao.

LoggiBUD (Loggi Benchmark for Urban Deliveries, licenca MIT) descreve cada
instancia CVRP em JSON:

    {"name": "rj-0-cvrp-0", "origin": {"lng": .., "lat": ..},
     "vehicle_capacity": <int>,
     "deliveries": [{"id": ..., "point": {"lng": .., "lat": ..}, "size": <int>}]}

(esquema do docs/quickstart.md da copia thnery/loggibud; NAO ha campo "region":
quando ausente, a regiao e derivada do prefixo do nome, ex.: "rj" em "rj-0-cvrp-0";
um campo "region" explicito, se existir, tem prioridade)

Conversao para ProblemInstance:
  * no 0 = origem (deposito); nos 1..n = entregas, na ordem do arquivo;
  * demanda = ``size``; coordenadas em (lng, lat), sistema "wgs84_lng_lat";
  * a instancia NAO traz matriz de distancias: matrix_origin = none. A matriz
    viaria e responsabilidade do S03 (OSRM); Haversine so como fallback
    explicito e rotulado;
  * nenhuma BKS existe para a Trilha B: a referencia e a melhor solucao
    experimental e os baselines (S05).

Limitacao registrada (E2-C): o repositorio oficial loggi/loggibud nao existe para
a API do GitHub e o link do dataset da copia encontrada retorna 404; nenhum
arquivo real do LoggiBUD foi obtido. O leitor foi corrigido (region opcional) e
e testado somente com fixtures escritas conforme o esquema documentado.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .instance import (
    CostConvention,
    InstanceError,
    MatrixOrigin,
    ProblemInstance,
    ProblemType,
    Provenance,
)

LOGGIBUD_LICENSE = "MIT"


class InstanceFormatError(InstanceError):
    """Arquivo fora do esquema esperado."""


def _need(obj: Mapping[str, Any], key: str, where: str):
    if not isinstance(obj, Mapping) or key not in obj:
        raise InstanceFormatError(f"campo obrigatorio ausente: {where}.{key}")
    return obj[key]


def _point(obj: Mapping[str, Any], where: str):
    p = _need(obj, "point", where) if "point" in obj else obj
    return (float(_need(p, "lng", where)), float(_need(p, "lat", where)))


def read_loggibud_cvrp(path: str | Path, provenance: Provenance) -> ProblemInstance:
    """Le uma instancia CVRP do LoggiBUD (JSON) e converte para ProblemInstance.

    ``provenance.license`` deve ser MIT; qualquer outra licenca e recusada para
    evitar rotular dado de outra origem como LoggiBUD.
    """
    if provenance.license.strip().upper() != LOGGIBUD_LICENSE:
        raise InstanceError(
            f"LoggiBUD e MIT; provenance.license={provenance.license!r} recusada"
        )
    path = Path(path)
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    name = str(_need(data, "name", "instance"))
    region = str(data["region"]) if "region" in data else name.split("-")[0]
    capacity = _need(data, "vehicle_capacity", "instance")
    origin = _point(_need(data, "origin", "instance"), "origin")
    deliveries = _need(data, "deliveries", "instance")
    if not isinstance(deliveries, list) or not deliveries:
        raise InstanceFormatError("instance.deliveries deve ser lista nao vazia")

    coords = [origin]
    demands = [0]
    ids = set()
    for k, d in enumerate(deliveries):
        did = str(_need(d, "id", f"deliveries[{k}]"))
        if did in ids:
            raise InstanceFormatError(f"id de entrega duplicado: {did}")
        ids.add(did)
        coords.append(_point(d, f"deliveries[{k}]"))
        size = _need(d, "size", f"deliveries[{k}]")
        demands.append(size)

    step = (
        "read_loggibud_cvrp: origem->no 0; entregas->nos 1..n na ordem do arquivo; "
        "demanda=size; coordenadas (lng,lat); matriz NAO fornecida "
        "(delegada ao S03); sem BKS"
    )
    return ProblemInstance(
        instance_id=name,
        problem_type=ProblemType.CVRP,
        depot=0,
        demands=tuple(demands),
        capacity=capacity,
        coordinates=tuple(coords),
        coordinate_system="wgs84_lng_lat",
        matrix=None,
        region=region,
        cost_convention=CostConvention(
            matrix_origin=MatrixOrigin.NONE,
            distance_type="none",
            rounding="none",
            objective="min_total_distance",
        ),
        provenance=provenance.with_transformation(step),
    )
