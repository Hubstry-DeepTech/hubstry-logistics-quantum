"""
Trilha B (E2-C): instancia derivada de fontes publicas + matriz viaria OSRM.

IMPORTANTE (proveniencia): os dados do LoggiBUD NAO estao acessiveis (repositorio
oficial ``loggi/loggibud`` inexistente para a API do GitHub; copia
``thnery/loggibud`` sem LICENSE e sem dados; link do dataset retorna 404). A
instancia aqui NAO e LoggiBUD. Ela e derivada do OpenStreetMap (ODbL):

  * pontos: coordenadas sorteadas (semente fixa) em um recorte do Rio de Janeiro
    e "ajustadas" a rede viaria pelo ``/nearest`` do OSRM local;
  * demandas: SINTETICAS (inteiros 1..10 por gerador semeado) - nao ha demanda real;
  * matriz: distancias (m) e duracoes (s) do ``/table`` do OSRM local (Docker, so
    no GitHub Actions; nunca o servidor publico).

Trilha B nunca e comparada com BKS: a referencia e a melhor solucao experimental
entre os solvers do proprio protocolo.
"""

from __future__ import annotations

import hashlib
import json
import random
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from data_layer.instance import (
    CostConvention,
    MatrixOrigin,
    Nature,
    ProblemInstance,
    ProblemType,
    Provenance,
)

SCHEMA = "hlq.trackb-prepared/1"
Getter = Callable[[str], Dict[str, Any]]


def http_get_json(url: str, timeout: float = 120.0) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "hubstry-trackb"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _assert_local(base_url: str) -> None:
    host = urllib.parse.urlparse(base_url).hostname
    if host not in ("127.0.0.1", "localhost"):
        raise ValueError(
            f"OSRM deve ser local (container no Actions); host {host!r} recusado - "
            "o servidor publico do OSRM nao pode ser usado para volume"
        )


def sample_candidates(
    get: Getter, base_url: str, bbox: Sequence[float], n: int, seed: int,
    max_snap_m: float = 250.0, tries_factor: int = 12,
) -> List[Dict[str, Any]]:
    """Sorteia ``n`` pontos unicos ajustados a rede viaria (OSRM /nearest)."""
    lon_min, lat_min, lon_max, lat_max = bbox
    rng = random.Random(seed)
    out: List[Dict[str, Any]] = []
    seen = set()
    for _ in range(n * tries_factor):
        if len(out) >= n:
            break
        lon, lat = rng.uniform(lon_min, lon_max), rng.uniform(lat_min, lat_max)
        try:
            resp = get(f"{base_url}/nearest/v1/driving/{lon:.6f},{lat:.6f}?number=1")
        except Exception:  # ponto sem rede proxima: descartado
            continue
        if resp.get("code") != "Ok" or not resp.get("waypoints"):
            continue
        w = resp["waypoints"][0]
        if w.get("distance", 1e9) > max_snap_m:
            continue
        loc = (round(w["location"][0], 6), round(w["location"][1], 6))
        if loc in seen:
            continue
        seen.add(loc)
        out.append({"lng": loc[0], "lat": loc[1], "snap_distance_m": round(w["distance"], 1)})
    return out


def osrm_table(get: Getter, base_url: str, coords: Sequence[Tuple[float, float]]) -> Tuple[List[List[float]], List[List[float]]]:
    path = ";".join(f"{lng:.6f},{lat:.6f}" for lng, lat in coords)
    resp = get(f"{base_url}/table/v1/driving/{path}?annotations=distance,duration")
    if resp.get("code") != "Ok":
        raise RuntimeError(f"OSRM /table falhou: {resp.get('code')} {resp.get('message')}")
    return resp["distances"], resp["durations"]


def build_prepared(
    get: Getter, base_url: str, cfg: Dict[str, Any], osm: Dict[str, Any],
) -> Dict[str, Any]:
    """Monta o documento preparado (pontos, demandas sinteticas, matriz OSRM)."""
    _assert_local(base_url)
    n = cfg["n_deliveries"]
    depot = sample_candidates(get, base_url, [cfg["depot_hint"][0] - 0.0005, cfg["depot_hint"][1] - 0.0005,
                                              cfg["depot_hint"][0] + 0.0005, cfg["depot_hint"][1] + 0.0005],
                              1, cfg["seed"], max_snap_m=500.0, tries_factor=50)
    if not depot:
        raise RuntimeError("nao foi possivel ajustar o deposito a rede viaria")
    cands = sample_candidates(get, base_url, cfg["sample_bbox"], n + cfg.get("spare", 25), cfg["seed"] + 1)
    coords = [(depot[0]["lng"], depot[0]["lat"])] + [(c["lng"], c["lat"]) for c in cands]
    dist, dur = osrm_table(get, base_url, coords)

    keep = [0]
    for i in range(1, len(coords)):
        row_ok = dist[0][i] is not None and dist[i][0] is not None and dur[0][i] is not None
        if row_ok and all(dist[i][j] is not None for j in keep):
            keep.append(i)
        if len(keep) == n + 1:
            break
    if len(keep) < n + 1:
        raise RuntimeError(f"apenas {len(keep) - 1} entregas alcancaveis de {n} pedidas")
    rng = random.Random(cfg["seed"] + 2)
    sizes = [rng.randint(cfg["size_min"], cfg["size_max"]) for _ in range(n)]
    deliveries = []
    for k, idx in enumerate(keep[1:]):
        c = cands[idx - 1]
        deliveries.append({"id": f"osm-rj-{k:03d}", "lng": c["lng"], "lat": c["lat"],
                           "snap_distance_m": c["snap_distance_m"], "size": sizes[k]})
    matrix_m = [[int(round(dist[a][b])) for b in keep] for a in keep]
    duration_s = [[int(round(dur[a][b])) for b in keep] for a in keep]
    doc = {
        "schema": SCHEMA,
        "name": cfg["name"],
        "region_label": cfg["region_label"],
        "nature": "derivada (pontos: rede viaria OSM; demandas: SINTETICAS; matriz: OSRM)",
        "not_loggibud": "dados do LoggiBUD nao estavam acessiveis; esta instancia NAO e LoggiBUD",
        "generator": {"seed": cfg["seed"], "sample_bbox": cfg["sample_bbox"], "n_deliveries": n,
                      "size_range": [cfg["size_min"], cfg["size_max"]],
                      "capacity": cfg["capacity"], "max_snap_m": 250.0},
        "depot": {"lng": depot[0]["lng"], "lat": depot[0]["lat"], "snap_distance_m": depot[0]["snap_distance_m"]},
        "capacity": cfg["capacity"],
        "deliveries": deliveries,
        "matrix_distance_m": matrix_m,
        "matrix_duration_s": duration_s,
        "osm": osm,
        "osrm": {"image": cfg["osrm_image"], "algorithm": cfg["osrm_algorithm"], "profile": "car.lua",
                 "endpoint": "local container only"},
    }
    doc["content_sha256"] = content_sha256(doc)
    return doc


def content_sha256(doc: Dict[str, Any]) -> str:
    payload = {k: v for k, v in doc.items() if k != "content_sha256"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def instance_from_prepared(doc: Dict[str, Any]) -> ProblemInstance:
    """ProblemInstance da Trilha B: instancia sem matriz + with_matrix(OSRM) (BKS invalidada)."""
    if doc.get("schema") != SCHEMA:
        raise ValueError("documento preparado com schema inesperado")
    if content_sha256(doc) != doc.get("content_sha256"):
        raise ValueError("content_sha256 do documento preparado nao confere")
    osm = doc["osm"]
    prov = Provenance(
        source_name="OpenStreetMap (Geofabrik) via OSRM - instancia derivada",
        url=osm["url"], version=osm["version"],
        license="ODbL 1.0 (c) OpenStreetMap contributors",
        sha256=osm["pbf_sha256"], nature=Nature.DERIVED,
        retrieved_at=osm.get("retrieved_at") or date.today().isoformat(),
        transformations=(
            f"osmium extract bbox {osm['extract_bbox']} (sha256 do recorte {osm['extract_sha256']})",
            f"OSRM {doc['osrm']['image']} {doc['osrm']['algorithm']} car.lua (local no Actions)",
            f"pontos sorteados (seed={doc['generator']['seed']}) e ajustados via /nearest; "
            "demandas SINTETICAS; NAO e LoggiBUD",
        ),
    )
    dep = doc["depot"]
    coords = [(dep["lng"], dep["lat"])] + [(d["lng"], d["lat"]) for d in doc["deliveries"]]
    base = ProblemInstance(
        instance_id=doc["name"], problem_type=ProblemType.CVRP, depot=0,
        demands=tuple([0] + [d["size"] for d in doc["deliveries"]]),
        capacity=doc["capacity"], coordinates=tuple(coords), coordinate_system="wgs84_lng_lat",
        matrix=None, region=doc["region_label"],
        cost_convention=CostConvention(MatrixOrigin.NONE, "none", "none", "min_total_distance_m"),
        provenance=prov,
    )
    return base.with_matrix(doc["matrix_distance_m"], MatrixOrigin.OSRM,
                            f"distancias OSRM em metros (inteiros), content_sha256={doc['content_sha256'][:16]}")


def load_prepared(protocol: Dict[str, Any], root: Optional[Path] = None):
    """Loader do runner para a Trilha B: devolve (instancias, registros, {})."""
    root = root or Path(__file__).resolve().parents[1]
    doc = json.loads((root / protocol["prepared_instance"]).read_text(encoding="utf-8"))
    inst = instance_from_prepared(doc)
    rec = {
        "instance_id": inst.instance_id, "track": protocol["track"],
        "n_customers": len(inst.customers), "capacity": inst.capacity,
        "matrix_origin": inst.cost_convention.matrix_origin.value, "rounding": "nint (metros inteiros)",
        "source": {"url": inst.provenance.url, "sha256": inst.provenance.sha256,
                   "license": inst.provenance.license, "nature": inst.provenance.nature.value,
                   "version": inst.provenance.version},
        "best_known": None,
        "reference": {"kind": "best_experimental", "cost": None, "solver_id": None, "seed": None},
        "prepared_content_sha256": doc["content_sha256"],
        "synthetic_demands": True,
        "not_loggibud": doc["not_loggibud"],
    }
    return [inst], [rec], {inst.instance_id: 0}
