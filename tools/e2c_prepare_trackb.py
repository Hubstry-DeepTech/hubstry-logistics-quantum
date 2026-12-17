#!/usr/bin/env python3
"""E2-C: prepara a instancia da Trilha B consultando o OSRM LOCAL (container no Actions).

    python tools/e2c_prepare_trackb.py --protocol benchmarks/protocol_e2c_trackb.json \
        --osm-json artifacts/osm.json --osrm http://127.0.0.1:5000

Recusa qualquer host que nao seja local (nunca o servidor publico do OSRM).
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hlq_bench import trackb  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--protocol", type=Path, required=True)
    ap.add_argument("--osm-json", type=Path, required=True)
    ap.add_argument("--osrm", default="http://127.0.0.1:5000")
    args = ap.parse_args()
    protocol = json.loads((ROOT / args.protocol).read_text(encoding="utf-8")) if not args.protocol.is_absolute() \
        else json.loads(args.protocol.read_text(encoding="utf-8"))
    gen = dict(protocol["generator"])
    cfg = {
        "name": gen["name"], "region_label": gen["region_label"], "seed": gen["seed"],
        "n_deliveries": gen["n_deliveries"], "size_min": gen["size_min"], "size_max": gen["size_max"],
        "capacity": gen["capacity"], "sample_bbox": gen["sample_bbox"], "depot_hint": gen["depot_hint"],
        "osrm_image": gen["osrm_image"], "osrm_algorithm": gen["osrm_algorithm"],
    }
    osm = json.loads(args.osm_json.read_text(encoding="utf-8"))
    doc = trackb.build_prepared(trackb.http_get_json, args.osrm, cfg, osm)
    out = ROOT / protocol["prepared_instance"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n = len(doc["deliveries"])
    m = doc["matrix_distance_m"]
    print(json.dumps({
        "prepared": str(out.relative_to(ROOT)), "content_sha256": doc["content_sha256"],
        "n_deliveries": n, "total_demand": sum(d["size"] for d in doc["deliveries"]),
        "capacity": doc["capacity"], "max_snap_m": max(d["snap_distance_m"] for d in doc["deliveries"]),
        "matrix_distance_m": {"min_offdiag": min(m[i][j] for i in range(n + 1) for j in range(n + 1) if i != j),
                              "max": max(max(r) for r in m)},
        "asymmetric_pairs": sum(1 for i in range(n + 1) for j in range(i) if m[i][j] != m[j][i]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
